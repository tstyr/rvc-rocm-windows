"""Compare Windows ROCm kernels and gradients with CPU FP32 references."""

import argparse
import json
import platform
import re
import sys
from contextlib import nullcontext
from copy import deepcopy
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from rvc.lib.amd_runtime import configure_miopen, rx7600_device

configure_miopen()

import torch
from torch import nn
from torch.nn import functional as F
from torch.nn.attention import SDPBackend, sdpa_kernel


def spectral(x):
    x = x.float()
    window = torch.hann_window(32, device=x.device)
    return torch.stft(x, 32, 8, window=window, return_complex=True).abs()


def training_stft(x):
    # HiFi-GAN at 40 kHz uses this window and hop on generated waveforms.
    x = F.pad(x.float().unsqueeze(1), (824, 824), mode="reflect").squeeze(1)
    window = torch.hann_window(2048, device=x.device)
    return torch.stft(
        x, 2048, 400, window=window, center=False, return_complex=True
    ).abs()


def attention(q, k, v):
    with sdpa_kernel(SDPBackend.MATH):
        return F.scaled_dot_product_attention(q, k, v)


def exercise(operation, inputs, device, precision):
    dtype = torch.float16 if precision == "fp16" else torch.float32
    xs = [x.detach().to(device=device, dtype=dtype).requires_grad_() for x in inputs]
    if isinstance(operation, nn.Module):
        operation = operation.to(device=device, dtype=dtype)
    context = (
        torch.autocast("cuda", torch.float16) if precision == "amp" else nullcontext()
    )
    with context:
        result = operation(*xs)
    result.float().square().mean().backward()
    gradients = [x.grad for x in xs]
    if isinstance(operation, nn.Module):
        gradients.extend(parameter.grad for parameter in operation.parameters())
    if result.device != xs[0].device or any(
        gradient is None or gradient.device != result.device for gradient in gradients
    ):
        raise RuntimeError("Forward and backward must run on the selected device.")
    return [result.detach().float().cpu()] + [g.detach().float().cpu() for g in gradients]


def optimizer_step(device, mixed):
    torch.manual_seed(13)
    model = nn.Conv1d(2, 3, 3).to(device)
    sample = torch.linspace(-1, 1, 32).reshape(1, 2, 16).to(device)
    initial = [p.detach().clone() for p in model.parameters()]
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.005, foreach=False)
    scaler = torch.amp.GradScaler("cuda", enabled=mixed, init_scale=128)
    optimizer.zero_grad(set_to_none=True)
    with torch.autocast("cuda", dtype=torch.float16, enabled=mixed):
        output = model(sample)
    if mixed and output.dtype != torch.float16:
        raise RuntimeError("AMP did not produce an FP16 convolution output.")
    loss = output.float().square().mean()
    scaler.scale(loss).backward()
    scaler.unscale_(optimizer)
    for p in model.parameters():
        if not torch.isfinite(p.grad).all().item():
            raise RuntimeError("Non-finite AdamW gradients.")
    scaler.step(optimizer)
    scaler.update()
    changes = [p.detach() - before for p, before in zip(model.parameters(), initial)]
    if not all(change.abs().max().item() > 0 for change in changes):
        raise RuntimeError("AdamW did not update the model parameters.")
    return [change.cpu() for change in changes]


def experimental_device(index, devices):
    if sys.platform != "win32" or not torch.version.hip:
        raise RuntimeError("Windows ROCm PyTorch is required.")
    if not 0 <= index < len(devices):
        raise RuntimeError("The experimental GPU index is not visible to ROCm.")
    arch = devices[index]["arch"].partition(":")[0]
    if not re.fullmatch(r"gfx[0-9a-f]+", arch):
        raise RuntimeError("The experimental GPU architecture could not be identified.")
    try:
        rocm = version("rocm")
        matching = (
            version(f"rocm-sdk-device-{arch}") == rocm
            and str(torch.__version__) == version(f"amd-torch-device-{arch}")
            and str(torch.__version__).partition("+rocm")[2] == rocm
        )
    except PackageNotFoundError:
        matching = False
    if not matching:
        raise RuntimeError("The matching TheRock device packages are not installed for this GPU.")
    return torch.device("cuda", index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--experimental-device", type=int, metavar="INDEX",
                        help="diagnose one visible GPU in FP32 with matching TheRock device packages")
    args = parser.parse_args()
    report = {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "hip": torch.version.hip,
        "checks": {},
        "pass": False,
    }
    try:
        report["rocm"] = version("rocm")
    except PackageNotFoundError:
        pass
    checks = report["checks"]
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)

    def record(next_check=None):
        if next_check:
            report["running"] = next_check
            print(f"Running {next_check}", flush=True)
        else:
            report.pop("running", None)
        output = json.dumps(report, ensure_ascii=False, indent=2)
        if args.report:
            args.report.write_text(output + "\n", encoding="utf-8")
        return output

    try:
        record("device_enumeration")
        report["visible_devices"] = []
        if torch.version.hip and torch.cuda.is_available():
            for index in range(torch.cuda.device_count()):
                gpu = torch.cuda.get_device_properties(index)
                report["visible_devices"].append({
                    "index": index, "name": gpu.name, "arch": gpu.gcnArchName,
                    "vram_bytes": gpu.total_memory,
                })
        experimental = args.experimental_device is not None
        if experimental:
            print("Experimental GPU diagnostics only. No RVC training is enabled.", flush=True)
            device = experimental_device(args.experimental_device, report["visible_devices"])
        else:
            device = rx7600_device()
        torch.cuda.set_device(device)
        properties = torch.cuda.get_device_properties(device)
        report.update(
            device=properties.name,
            device_index=device.index,
            arch=properties.gcnArchName,
            vram_bytes=properties.total_memory,
        )
        print(json.dumps(report, ensure_ascii=False), flush=True)
        torch.cuda.reset_peak_memory_stats(device)
        torch.manual_seed(42)
        sample = torch.randn(2, 3, 32)
        token = torch.randn(2, 2, 8, 16)
        operations = {
            "matmul": (torch.matmul, (torch.randn(17, 32), torch.randn(32, 19))),
            "conv1d": (nn.Conv1d(3, 5, 5), (sample,)),
            "conv2d": (nn.Conv2d(3, 5, (3, 1)), (sample.reshape(2, 3, 8, 4),)),
            "conv_transpose1d": (nn.ConvTranspose1d(3, 5, 8, stride=4), (sample,)),
            "fft": (lambda x: torch.fft.rfft(x.float()).abs(), (sample,)),
            "stft": (spectral, (sample.reshape(6, 32),)),
            "stft_40k_training": (training_stft, (torch.randn(1, 12800),)),
            "attention": (attention, (token, token, token)),
            "weight_norm": (nn.utils.parametrizations.weight_norm(nn.Conv1d(3, 5, 3)), (sample,)),
            "autograd": (lambda x: x.sin() * x, (sample,)),
        }
        for name, (operation, inputs) in operations.items():
            reference = exercise(operation, inputs, "cpu", "fp32")
            for precision in (("fp32",) if experimental else ("fp32", "fp16", "amp")):
                label = f"{name}/{precision}"
                record(label)
                try:
                    if isinstance(operation, nn.Module):
                        gpu_operation = deepcopy(operation)
                    else:
                        gpu_operation = operation
                    actual = exercise(gpu_operation, inputs, device, precision)
                    torch.cuda.synchronize(device)
                    rtol, atol = (0.002, 0.0002) if precision == "fp32" else (0.03, 0.01)
                    if name == "stft_40k_training" and precision == "fp16":
                        # Input quantization accumulates across the longer FFT window.
                        atol = 0.04
                    for value, expected in zip(actual, reference, strict=True):
                        torch.testing.assert_close(value, expected, rtol=rtol, atol=atol)
                    checks[label] = "pass"
                except (AssertionError, RuntimeError) as error:
                    checks[label] = str(error)
        for name, function in (
            ("tensor_transfer", lambda: torch.testing.assert_close(sample.to(device).cpu(), sample)),
            ("adamw/fp32", lambda: torch.testing.assert_close(optimizer_step(device, False), optimizer_step("cpu", False), atol=1e-6, rtol=0.002)),
            ("adamw/amp", lambda: torch.testing.assert_close(optimizer_step(device, True), optimizer_step("cpu", False), atol=0.0001, rtol=0.03)),
        ):
            if experimental and name == "adamw/amp":
                continue
            record(name)
            try:
                function()
                checks[name] = "pass"
            except (AssertionError, RuntimeError) as error:
                checks[name] = str(error)
        record("vram_accounting")
        report["peak_allocated_bytes"] = torch.cuda.max_memory_allocated(device)
        report["peak_reserved_bytes"] = torch.cuda.max_memory_reserved(device)
        checks["vram_accounting"] = "pass" if 0 < report["peak_allocated_bytes"] <= report["peak_reserved_bytes"] <= properties.total_memory else "invalid memory readings"
    except Exception as error:
        report["error"] = str(error)
    report["pass"] = "error" not in report and all(result == "pass" for result in checks.values())
    print(record(), flush=True)
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
