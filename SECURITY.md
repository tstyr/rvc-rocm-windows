# Security

The release candidate is intended for use on a trusted local machine. Review any source changes before exposing the Gradio server beyond localhost.

Use GitHub's private vulnerability reporting from the repository Security tab when it is enabled. If private reporting is unavailable, open an issue asking the maintainer for a private reporting channel. Share the version, affected component, and a minimal reproduction with test files. Keep credentials, private paths, recordings, and model weights out of public issues.

Use inference models and indexes from sources you trust. The installer verifies the hashes of the 40 kHz assets it obtains. Local setup, GPU diagnostics, and training logs can contain paths and system details. Remove identifying information before sharing them. [Release security review](docs/publishing.md#history-review)


Model information in the web UI uses restricted checkpoint loading. For a legacy checkpoint you created or verified, run the inspection module from a local terminal with `--trusted-legacy-pickle`. This option permits Python object loading, which can execute code. Avoid using it for community downloads of uncertain origin.

```powershell
python -m rvc.train.process.model_information --trusted-legacy-pickle --pth-path path/to/checkpoint.pth
```
