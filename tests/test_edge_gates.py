"""Tests for gates/: media, files, publish, run_gates. Media tests skip when ffmpeg is missing."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATES = os.path.join(ROOT, "gates")
HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, **kw)


def media(path, *extra):
    return run([sys.executable, os.path.join(GATES, "media_gate.py"), path, "--json"] + list(extra))


def failed_checks(r):
    return json.loads(r.stdout)["failed"]


def make_clip(path, audio_filter="volume=7dB", video_filter="null", audio=True):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=d=6:s=160x120:r=10"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=f=1000:d=6", "-af", audio_filter]
    cmd += ["-vf", video_filter, "-c:v", "mpeg4"] + (["-c:a", "aac"] if audio else []) + [path]
    r = run(cmd)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not installed")
class MediaGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="lm-media-")
        t = cls.tmp
        cls.clean = os.path.join(t, "clean.mp4")
        make_clip(cls.clean)
        cls.silent = os.path.join(t, "silent.mp4")
        make_clip(cls.silent, "volume='if(between(t,2,4),0,1)':eval=frame,volume=7dB")
        cls.black = os.path.join(t, "black.mp4")
        make_clip(cls.black, video_filter="drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,2,3.5)'")
        cls.quiet = os.path.join(t, "quiet.mp4")
        make_clip(cls.quiet, "volume=-9dB")
        cls.noaudio = os.path.join(t, "noaudio.mp4")
        make_clip(cls.noaudio, audio=False)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_clean_passes(self):
        r = media(self.clean)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads(r.stdout)["verdict"], "PASS")

    def test_silent_gap_fails_only_dead_air(self):
        r = media(self.silent)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(failed_checks(r), ["dead_air"])

    def test_black_segment_fails_only_black(self):
        r = media(self.black)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(failed_checks(r), ["black"])

    def test_quiet_fails_only_loudness(self):
        r = media(self.quiet)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(failed_checks(r), ["loudness"])

    def test_missing_audio_fails_audio_check(self):
        r = media(self.noaudio)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(failed_checks(r), ["audio"])

    def test_duration_bounds(self):
        self.assertEqual(failed_checks(media(self.clean, "--max-duration", "3")), ["duration"])

    def test_zero_length_and_missing_file_exit_2(self):
        empty = os.path.join(self.tmp, "empty.mp4")
        open(empty, "w").close()
        self.assertEqual(media(empty).returncode, 2)
        self.assertEqual(media(os.path.join(self.tmp, "nope.mp4")).returncode, 2)

    def test_garbage_file_exit_2(self):
        junk = os.path.join(self.tmp, "junk.mp4")
        with open(junk, "w") as f:
            f.write("not a media file")
        self.assertEqual(media(junk).returncode, 2)


class FileGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="lm-files-")
        with open(os.path.join(self.tmp, "a.json"), "w") as f:
            json.dump({"x": 1, "y": 2}, f)
        with open(os.path.join(self.tmp, "b.txt"), "w") as f:
            f.write("hello world\nline two\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def gate(self, checks):
        spec = os.path.join(self.tmp, "spec.json")
        with open(spec, "w") as f:
            json.dump({"checks": checks}, f)
        return run([sys.executable, os.path.join(GATES, "file_gate.py"), spec, "--base", self.tmp, "--json"])

    def test_all_pass(self):
        r = self.gate([{"path": "a.json", "json_valid": True, "required_keys": ["x", "y"], "min_bytes": 3},
                       {"path": "b.txt", "must_match": ["hello"], "must_not_match": ["secret"],
                        "max_lines": 5, "max_bytes": 100},
                       {"command": "true"}])
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_each_failure_kind(self):
        bad = [{"path": "missing.txt"}, {"path": "b.txt", "must_match": ["absent"]},
               {"path": "b.txt", "must_not_match": ["hello"]}, {"path": "b.txt", "max_lines": 1},
               {"path": "b.txt", "min_bytes": 1000}, {"path": "a.json", "required_keys": ["z"]},
               {"path": "b.txt", "json_valid": True}, {"command": "false"}]
        for entry in bad:
            with self.subTest(entry=entry):
                self.assertEqual(self.gate([entry]).returncode, 1)

    def test_bad_spec_exit_2(self):
        r = run([sys.executable, os.path.join(GATES, "file_gate.py"), os.path.join(self.tmp, "none.json")])
        self.assertEqual(r.returncode, 2)


@unittest.skipUnless(shutil.which("bash") and shutil.which("grep"), "needs bash")
class PublishGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="lm-pub-")
        self.tree = os.path.join(self.tmp, "tree")
        os.mkdir(self.tree)
        with open(os.path.join(self.tree, "ok.txt"), "w") as f:
            f.write("nothing to see here\n")
        self.words = os.path.join(self.tmp, "words.regex")
        with open(self.words, "w") as f:
            f.write("# demo list\nforbiddenword|otherthing\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def gate(self, *extra):
        return run(["bash", os.path.join(GATES, "publish_gate.sh"), "--root", self.tree, "--no-scanners"] + list(extra))

    def test_clean_tree_passes(self):
        self.assertEqual(self.gate("--words", self.words).returncode, 0)

    def test_forbidden_word_fails_case_insensitive(self):
        with open(os.path.join(self.tree, "x.md"), "w") as f:
            f.write("this has a ForbiddenWord inside\n")
        r = self.gate("--words", self.words)
        self.assertEqual(r.returncode, 1)
        self.assertIn("x.md", r.stdout)

    def test_secret_shape_fails_and_value_is_hidden(self):
        secret = "AKIA" + "ABCDEFGHIJKLMNOP"  # built at run time so this file never holds the shape
        with open(os.path.join(self.tree, "conf.txt"), "w") as f:
            f.write("key = %s\n" % secret)
        r = self.gate("--secrets-only")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(secret, r.stdout)

    def test_no_words_file_cannot_run(self):
        self.assertEqual(self.gate().returncode, 2)
        self.assertEqual(self.gate("--words", os.path.join(self.tmp, "none")).returncode, 2)

    def test_secrets_only_passes_clean(self):
        self.assertEqual(self.gate("--secrets-only").returncode, 0)


class RunGates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="lm-all-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def spec(self, gates):
        p = os.path.join(self.tmp, "config.json")
        with open(p, "w") as f:
            json.dump({"gates": gates}, f)
        return run([sys.executable, os.path.join(GATES, "run_gates.py"), "--config", p, "--json"])

    def files_spec(self, ok):
        p = os.path.join(self.tmp, "fspec.json")
        with open(p, "w") as f:
            json.dump({"checks": [{"command": "true" if ok else "false"}]}, f)
        return p

    def test_pass_and_fail(self):
        self.assertEqual(self.spec([{"type": "files", "args": [self.files_spec(True)]}]).returncode, 0)
        self.assertEqual(self.spec([{"type": "files", "args": [self.files_spec(False)]}]).returncode, 1)

    def test_fails_closed(self):
        r = self.spec([{"type": "files", "args": [os.path.join(self.tmp, "missing.json")]}])
        self.assertEqual(r.returncode, 1)
        self.assertFalse(json.loads(r.stdout)["gates"][0]["ran"])
        self.assertEqual(self.spec([{"type": "nonsense"}]).returncode, 1)
        self.assertEqual(self.spec([{"type": "media", "args": [os.path.join(self.tmp, "none.mp4")]}]).returncode, 1)

    def test_one_failure_among_passes_fails(self):
        r = self.spec([{"type": "files", "args": [self.files_spec(True)]},
                       {"type": "files", "args": [self.files_spec(False)]}])
        self.assertEqual(r.returncode, 1)

    def test_no_gates_is_not_a_pass(self):
        self.assertEqual(self.spec([]).returncode, 2)


if __name__ == "__main__":
    unittest.main()
