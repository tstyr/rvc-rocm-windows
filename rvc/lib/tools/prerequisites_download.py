import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tqdm import tqdm
import requests
from rvc.lib.tools.http_download import download_http

url_base = "https://huggingface.co/IAHispano/Applio/resolve/main/Resources"

AMD_ASSET_REVISION = "4d83961296ca8f23007b7df994de7d7086b0d36e"
AMD_ASSET_HASHES = {
    "predictors/rmvpe.pt": "6d62215f4306e3ca278246188607209f09af3dc77ed4232efdd069798c4ec193",
    "embedders/contentvec/pytorch_model.bin": "d8dd400e054ddf4e6be75dab5a2549db748cc99e756a097c496c099f65a4854e",
    "embedders/contentvec/config.json": "2ddde063b795d38d9051a7215a092fecf4cfe148b54251e38de51d88d356898b",
    "pretrained_v2/f0G40k.pth": "3b2c44035e782c4b14ddc0bede9e2f4a724d025cd073f736d4f43708453adfcb",
    "pretrained_v2/f0D40k.pth": "6b6ab091e70801b28e3f41f335f2fc5f3f35c75b39ae2628d419644ec2b0fa09",
}

pretraineds_hifigan_list = [
    (
        "pretrained_v2/",
        [
            "f0D32k.pth",
            "f0D40k.pth",
            "f0D48k.pth",
            "f0G32k.pth",
            "f0G40k.pth",
            "f0G48k.pth",
        ],
    ),
]
pretraineds_refinegan_list = [
    (
        "refinegan/",
        [
            "f0D24k.pth",
            "f0G24k.pth",
            "f0D32k.pth",
            "f0G32k.pth",
        ],
    ),
]
models_list = [("predictors/", ["rmvpe.pt", "fcpe.pt", "swift.onnx"])]
embedders_list = [("embedders/contentvec/", ["pytorch_model.bin", "config.json"])]
executables_list = [
    ("", ["ffmpeg.exe", "ffprobe.exe"]),
]

folder_mapping_list = {
    "pretrained_v2/": "rvc/models/pretraineds/hifi-gan/",
    "refinegan/": "rvc/models/pretraineds/refinegan/",
    "embedders/contentvec/": "rvc/models/embedders/contentvec/",
    "predictors/": "rvc/models/predictors/",
    "formant/": "rvc/models/formant/",
}


def is_downloaded(file):
    return os.path.isfile(file) and os.path.getsize(file) > 0


def get_file_size_if_missing(file_list):
    """
    Calculate the total size of files to be downloaded only if they do not exist locally.
    """
    total_size = 0
    for remote_folder, files in file_list:
        local_folder = folder_mapping_list.get(remote_folder, "")
        for file in files:
            destination_path = os.path.join(local_folder, file)
            if not is_downloaded(destination_path):
                url = f"{url_base}/{remote_folder}{file}"
                # Size discovery only controls progress; it must never prevent
                # downloading when HEAD is unsupported or has no Content-Length.
                try:
                    with requests.head(
                        url, allow_redirects=True, timeout=30
                    ) as response:
                        response.raise_for_status()
                        total_size += int(response.headers.get("content-length", 0))
                except (requests.RequestException, ValueError):
                    pass
    return total_size


def download_file(url, destination_path, global_bar):
    """
    Download a file from the given URL to the specified destination path,
    updating the global progress bar as data is downloaded.
    """

    previous = 0

    def progress(received, total):
        nonlocal previous
        global_bar.update(received - previous)
        previous = received

    download_http(url, destination_path, progress=progress)


def download_mapping_files(file_mapping_list, global_bar):
    """
    Download all files in the provided file mapping list using a thread pool executor,
    and update the global progress bar as downloads progress.
    """
    with ThreadPoolExecutor() as executor:
        futures = []
        for remote_folder, file_list in file_mapping_list:
            local_folder = folder_mapping_list.get(remote_folder, "")
            for file in file_list:
                destination_path = os.path.join(local_folder, file)
                if not is_downloaded(destination_path):
                    url = f"{url_base}/{remote_folder}{file}"
                    futures.append(
                        executor.submit(
                            download_file, url, destination_path, global_bar
                        )
                    )
        for future in futures:
            future.result()


def split_pretraineds(pretrained_list):
    f0_list = []
    non_f0_list = []
    for folder, files in pretrained_list:
        f0_files = [f for f in files if f.startswith("f0")]
        non_f0_files = [f for f in files if not f.startswith("f0")]
        if f0_files:
            f0_list.append((folder, f0_files))
        if non_f0_files:
            non_f0_list.append((folder, non_f0_files))
    return f0_list, non_f0_list


pretraineds_hifigan_list, _ = split_pretraineds(pretraineds_hifigan_list)


def calculate_total_size(
    pretraineds_hifigan,
    models,
    exe,
):
    """
    Calculate the total size of all files to be downloaded based on selected categories.
    """
    total_size = 0
    if models:
        total_size += get_file_size_if_missing(models_list)
        total_size += get_file_size_if_missing(embedders_list)
    if exe and os.name == "nt":
        total_size += get_file_size_if_missing(executables_list)
    total_size += get_file_size_if_missing(pretraineds_hifigan)
    if pretraineds_hifigan:
        total_size += get_file_size_if_missing(pretraineds_refinegan_list)
    return total_size


def prequisites_download_pipeline(
    pretraineds_hifigan,
    models,
    exe,
):
    """
    Manage the download pipeline for different categories of files.
    """
    total_size = calculate_total_size(
        pretraineds_hifigan_list if pretraineds_hifigan else [],
        models,
        exe,
    )

    with tqdm(
        total=total_size or None,
        unit="iB",
        unit_scale=True,
        desc="Downloading all files",
    ) as global_bar:
        if models:
            download_mapping_files(models_list, global_bar)
            download_mapping_files(embedders_list, global_bar)
        if exe:
            if os.name == "nt":
                download_mapping_files(executables_list, global_bar)
            else:
                print("No executables needed")
        if pretraineds_hifigan:
            download_mapping_files(pretraineds_hifigan_list, global_bar)
            download_mapping_files(pretraineds_refinegan_list, global_bar)


def ensure_amd_assets():
    source = f"https://huggingface.co/IAHispano/Applio/resolve/{AMD_ASSET_REVISION}/Resources"
    for remote, expected in AMD_ASSET_HASHES.items():
        directory, filename = remote.rsplit("/", 1)
        destination = Path(folder_mapping_list[f"{directory}/"]) / filename
        if not destination.is_file():
            print(f"Downloading {filename}", flush=True)
            with tqdm(unit="B", unit_scale=True, desc=filename) as bar:
                def report(received, total):
                    bar.total = total or None
                    bar.update(received - bar.n)

                download_http(f"{source}/{remote}", destination, progress=report, sha256=expected)
        with destination.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        if digest != expected:
            raise RuntimeError(
                f"Checksum mismatch for {destination}. Move that file aside and run setup again."
            )


def ensure_pretrained(vocoder, sample_rate):
    """Download only the default G/D pair needed for this training run."""
    rates = {"HiFi-GAN": (32000, 40000, 48000), "RefineGAN": (24000, 32000)}
    if vocoder not in rates or int(sample_rate) not in rates[vocoder]:
        raise ValueError(f"Unsupported pretrained: {vocoder} at {sample_rate} Hz")
    remote = "pretrained_v2/" if vocoder == "HiFi-GAN" else "refinegan/"
    files = [f"f0{kind}{int(sample_rate) // 1000}k.pth" for kind in ("G", "D")]
    mapping = [(remote, files)]
    paths = [
        os.path.abspath(os.path.join(folder_mapping_list[remote], file))
        for file in files
    ]
    if not all(is_downloaded(file) for file in paths):
        print(
            f"Downloading default {vocoder} pretrains ({sample_rate} Hz)...", flush=True
        )
        with tqdm(
            total=None, unit="iB", unit_scale=True, desc="Downloading pretrains"
        ) as bar:
            download_mapping_files(mapping, bar)
    if not all(is_downloaded(file) for file in paths):
        raise RuntimeError("Default pretrains are missing; training cannot start.")
    return tuple(paths)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Applio Prerequisites Downloader")
    parser.add_argument("--pretraineds-hifigan", action="store_true", default=False)
    parser.add_argument("--models", action="store_true", default=False)
    parser.add_argument("--amd-assets", action="store_true", help="Get the pinned 40 kHz AMD assets.")
    parser.add_argument("--exe", action="store_true", default=False)
    parser.add_argument("--vocoder", choices=["HiFi-GAN", "RefineGAN"])
    parser.add_argument("--sample-rate", type=int)
    args = parser.parse_args()

    if args.amd_assets:
        ensure_amd_assets()
    elif args.vocoder:
        if not args.sample_rate:
            parser.error("--sample-rate is required with --vocoder")
        ensure_pretrained(args.vocoder, args.sample_rate)
    else:
        prequisites_download_pipeline(args.pretraineds_hifigan, args.models, args.exe)
    print("Prerequisites installed successfully.")
