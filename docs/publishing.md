# Publishing

| Field | Suggested value |
| --- | --- |
| Repository | `rvc-rocm-windows` |
| Description | Unofficial Applio fork for RVC v2 training on Radeon RX 7600 under native Windows using AMD TheRock. |
| Topics | `rvc`, `voice-conversion`, `applio`, `rocm`, `amd`, `radeon`, `windows`, `pytorch` |
| Initial tag | `v0.1.0-alpha.1` |
| Release type | Pre-release |
| Suggested commit message | `Prepare Windows ROCm source release` |

Use the release notes in [English](release-v0.1.0.md) and [Japanese](release-v0.1.0.ja.md), the [test report](../TEST_REPORT.md), and the [final audit](release-audit.ja.md) for the release decision. CI creates an artifact for review. To package a committed source tree locally, use `python scripts/package_release.py --version v0.1.0-alpha.1`. Verify the ZIP and checksum before attaching them to a draft.

Release requires a reproducible fresh setup, RX 7600 training and resume, both model outputs, conversion in an independent RVC consumer, source and dependency review, and a tested recovery path. Keep the candidate local until any outstanding gate is resolved and the maintainer authorizes publication.

## History review

The first public commit imports the audited source snapshot into a new Git repository. Scan the final Git history and unpacked ZIP for credentials before publishing. Keep the previous clone and the detailed credential audit private.

## Source-only initial import

Extract the reviewed ZIP into an empty directory outside the existing clone. Check the ZIP's SHA-256 against the reviewed checksum before extracting. In the extracted project root, create a local repository:

```powershell
git init -b main
git add --force -- .
git diff --cached --stat
git commit -m "Import audited Windows ROCm alpha source"
git rev-list --all --count
git remote -v
```

Use `--force` only in this fresh, reviewed extraction so that inherited tracked assets still appear even if their filenames match an ignore rule. The initial repository should have one commit and no remotes. Compare the staged files to the ZIP entries and retain `LICENSE`, `TERMS_OF_USE.md`, `licenses/`, `THIRD_PARTY_NOTICES.md`, and the upstream attribution in the README. Keep the original clone and its history private. Confirm the repository owner and display identity before authorizing publication.

Upstream source lineage is pinned to Applio `b04a24ba`. The project's RVC license copy is from RVC WebUI `81eed5e`. [Applio source](https://github.com/IAHispano/Applio/tree/b04a24ba) · [RVC license](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/blob/81eed5e/LICENSE)
