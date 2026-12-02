import os
from pathlib import Path

import gradio as gr

from rvc.lib.tools.dataset_builder import DatasetError, MODELS, build_dataset, dataset_folder_name


def dataset_builder_ui(datasets_path, dataset_path, cut_preprocess, get_choices, i18n, enable_demucs):
    methods = [(i18n("MVSep"), "mvsep")]
    if enable_demucs:
        methods.append((i18n("Local Demucs (RX 7600)"), "demucs"))
    methods.append((i18n("Silence slicing only"), "local"))
    with gr.Accordion(i18n("Create dataset from a stream or file"), open=False):
        url = gr.Textbox(label=i18n("Media URL"), placeholder="https://…")
        local_file = gr.File(label=i18n("Or choose an audio or video file"), type="filepath",
                             file_types=["audio", "video"])
        name = gr.Textbox(label=i18n("Dataset Name"))
        method = gr.Radio(label=i18n("Vocal separation"), choices=methods, value="mvsep")
        with gr.Column() as mvsep_settings:
            token = gr.Textbox(label=i18n("MVSep API token"), type="password",
                               info=i18n("Leave blank to use MVSEP_API_TOKEN."))
            model = gr.Dropdown(label=i18n("MVSep model"), choices=[(label, key) for key, label in MODELS.items()], value=40)
            upload = gr.Checkbox(label=i18n("I have permission to use this audio and agree to send it to MVSep."))
        with gr.Row():
            threshold = gr.Slider(-80, -10, value=-40, step=1, label=i18n("Silence threshold (dBFS)"))
            min_silence = gr.Slider(0.1, 5, value=0.45, step=0.05, label=i18n("Minimum silence (seconds)"))
            min_clip = gr.Slider(1, 5, value=1, step=0.1, label=i18n("Minimum clip length (seconds)"))
        start = gr.Button(i18n("Create dataset"))
        status = gr.Textbox(label=i18n("Dataset creation status"), interactive=False)

    def prepare(media_url, media_file, dataset_name, separation, api_token, sep_model, allow_upload,
                silence_db, silence_seconds, min_clip_seconds, progress=gr.Progress()):
        if separation == "mvsep" and not allow_upload:
            raise gr.Error(i18n("Confirm that you have permission to upload the audio to MVSep."))

        def report(stage, done, total):
            message = i18n(stage)
            if total is None:
                progress(None, desc=message)
            else:
                progress((done, total), desc=f"{message} ({done}/{total})")

        try:
            output = Path(datasets_path) / dataset_folder_name(dataset_name or "")
            count, seconds = build_dataset(
                source=media_file, url=(media_url or "").strip(), output=output,
                mode=separation, token=api_token, model=sep_model,
                threshold=silence_db, min_silence=silence_seconds, min_clip=min_clip_seconds, report=report,
            )
        except DatasetError as error:
            raise gr.Error(i18n(str(error))) from None
        except OSError:
            raise gr.Error(i18n("Could not read or write a dataset file. Check free space and permissions.")) from None
        relative = os.path.relpath(output)
        message = i18n("Saved {count} WAV files ({seconds:.1f} s) to {path}").format(
            count=count, seconds=seconds, path=relative,
        )
        return gr.update(choices=get_choices(), value=relative), "Skip", message, ""

    method.change(lambda selected: gr.update(visible=selected == "mvsep"),
                  inputs=method, outputs=mvsep_settings, queue=False)
    start.click(
        prepare, inputs=[url, local_file, name, method, token, model, upload, threshold, min_silence, min_clip],
        outputs=[dataset_path, cut_preprocess, status, token], api_visibility="private", concurrency_limit=1,
    )
