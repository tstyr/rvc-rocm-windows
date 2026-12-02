from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import wave

from rvc.lib.tools import dataset_builder as builder


class DatasetBuilderTests(unittest.TestCase):
    def test_silence_and_maximum_length(self):
        log = "silence_start: 0\nsilence_end: 2\nsilence_start: 15\nsilence_end: 17\nsilence_start: 17.5"
        ranges = list(builder._clip_ranges(log, 20 * builder.SAMPLE_RATE, 1))
        self.assertEqual(len(ranges), 2)
        self.assertEqual(ranges[0][0], 76400)
        self.assertEqual(ranges[-1][-1], 603600)
        self.assertEqual(ranges[0][1], ranges[1][0])
        self.assertTrue(all(0 < end - start <= 400_000 for start, end in ranges))
        self.assertEqual(list(builder._clip_ranges("silence_start: 0\nsilence_end: 10", 400_000, 1)), [])

    def test_paths_and_vocal_selection(self):
        for name in ("../private", "CON", "COM¹", "bad/name"):
            with self.assertRaises(builder.DatasetError):
                builder.dataset_folder_name(name)
        self.assertEqual(builder.dataset_folder_name("音声_01"), "音声_01")
        for url in ("file:///demo.wav", "https://name:secret@example.com/", "-o"):
            with self.assertRaises(builder.DatasetError):
                builder._public_media_url(url)
        vocals = "https://sg.mvsep.com/separation/vocals.flac"
        files = [{"type": "instrumental", "url": "https://sg.mvsep.com/separation/instrum.flac"},
                 {"type": "vocals", "url": vocals}]
        self.assertEqual(builder._vocals_url(files), vocals)
        files[1]["url"] = "https://sg.mvsep.com.example.com/vocals.flac"
        with self.assertRaises(builder.DatasetError):
            builder._vocals_url(files)

    def test_mvsep_upload_poll_and_save_only_vocals(self):
        def response(payload):
            return SimpleNamespace(status_code=200, json=lambda: payload)

        session = Mock()
        session_context = Mock()
        session_context.__enter__ = Mock(return_value=session)
        session_context.__exit__ = Mock(return_value=False)
        fake = SimpleNamespace(Session=lambda: session_context, RequestException=OSError)
        upload = Mock()
        upload.__enter__ = Mock(return_value=response({"success": True, "data": {"hash": "job"}}))
        upload.__exit__ = Mock(return_value=False)
        session.post.return_value = upload
        status = Mock()
        status.__enter__ = Mock(side_effect=[
            response({"success": True, "status": "waiting", "data": {}}),
            response({"success": True, "status": "done", "data": {"files": [
                {"type": "instrumental", "url": "https://mvsep.com/i.flac"},
                {"type": "vocals", "url": "https://sg.mvsep.com/v.flac"},
            ]}}),
        ])
        status.__exit__ = Mock(return_value=False)
        download = Mock()
        download.__enter__ = Mock(return_value=SimpleNamespace(
            status_code=200, is_redirect=False, iter_content=lambda **_: [b"vocals"],
        ))
        download.__exit__ = Mock(return_value=False)
        session.get.side_effect = [status, status, download]
        with TemporaryDirectory() as temp, patch.dict(sys.modules, {"requests": fake}), patch.object(builder.time, "sleep"):
            chunk = Path(temp) / "part.wav"
            chunk.write_bytes(b"audio")
            target = Path(temp) / "vocals.flac"
            builder._separate(chunk, target, "test-token", 40, 1, Mock())
            self.assertEqual(target.read_bytes(), b"vocals")
        self.assertEqual(session.post.call_args.kwargs["data"]["is_demo"], "0")
        self.assertFalse(session.post.call_args.kwargs["allow_redirects"])
        self.assertEqual(session.get.call_args_list[0].kwargs["params"], {"hash": "job"})
        self.assertEqual(session.get.call_args.args, ("https://sg.mvsep.com/v.flac",))
        self.assertNotIn("api_token", str(session.get.call_args_list))

    def test_local_demucs_outputs_clips_without_using_mvsep(self):
        def separate(_source, stem, _report):
            stem.write_bytes(b"local stem")

        def write_clips(stem, _work, ready, _prefix, *_settings):
            self.assertEqual(stem.read_bytes(), b"local stem")
            (ready / "clip_0001.wav").write_bytes(b"clip")
            return 1, builder.SAMPLE_RATE

        with (
            TemporaryDirectory() as temp,
            patch.object(builder, "find_spec", return_value=True),
            patch.object(builder, "_separate_local", side_effect=separate),
            patch.object(builder, "_separate") as mvsep,
            patch.object(builder, "_write_clips", side_effect=write_clips),
        ):
            root = Path(temp)
            source = root / "source.wav"
            source.touch()
            output = root / "dataset"
            self.assertEqual(builder.build_dataset(source=source, output=output, mode="demucs"), (1, 1.0))
            self.assertEqual([p.name for p in output.iterdir()], ["clip_0001.wav"])
            mvsep.assert_not_called()

    @unittest.skipUnless(shutil.which("ffmpeg"), "requires FFmpeg")
    def test_local_audio_and_split_keep_units_separate(self):
        pattern = "aevalsrc=if(between(t\\,1\\,3)+between(t\\,4\\,6)\\,0.5*sin(2*PI*440*t)\\,0):d=7:s=40000"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", pattern, str(source)], check=True)
            count, seconds = builder.build_dataset(output=root / "clips", source=source, mode="local")
            self.assertEqual(count, 2)
            self.assertAlmostEqual(seconds, 4.36, places=1)
            for clip in (root / "clips").glob("*.wav"):
                with wave.open(str(clip), "rb") as wav:
                    self.assertEqual((wav.getnchannels(), wav.getsampwidth(), wav.getframerate()), (1, 2, 40000))
            with patch.object(builder, "UPLOAD_SECONDS", 2):
                count, seconds = builder.build_dataset(output=root / "parts", source=source, mode="split")
            self.assertEqual((count, seconds), (4, 7))
            lengths = []
            for part in sorted((root / "parts").glob("*.wav")):
                with wave.open(str(part), "rb") as wav:
                    self.assertEqual(wav.getnchannels(), 2)
                    lengths.append(wav.getnframes())
            self.assertEqual(lengths, [80000, 80000, 80000, 40000])
            with self.assertRaisesRegex(builder.DatasetError, "already exists"):
                builder.build_dataset(output=root / "clips", source=source, mode="local")
            self.assertFalse(any(root.glob(builder.WORK_PREFIX + "*")))
