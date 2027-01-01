import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))
import leitstand
from leitstand import collect, finding, main, render


class LeitstandTest(unittest.TestCase):
    def test_failed_lab_is_reported_and_others_continue(self):
        def broken():
            raise RuntimeError("kaputt")

        findings, status = collect({"A": broken, "B": lambda: [finding("B", "Hoch", "x", "y")]})
        self.assertIn("NICHT GEPRÜFT", status["A"])
        self.assertEqual(len(findings), 1)

    def test_output_is_escaped(self):
        self.assertNotIn("<script>", render([finding("A", "HOCH", "<script>", "y")], {}, True))

    def test_partial_run_marks_unselected_without_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub" / "bericht.html"
            with mock.patch.object(leitstand, "pii", return_value=[]):
                rc = main(["--scan", tmp, "--out", str(out)])
            self.assertEqual(rc, 0)
            page = out.read_text(encoding="utf-8")
            self.assertIn("NICHT AUSGEWÄHLT", page)
            self.assertNotIn("NICHT GEPRÜFT", page)

    def test_failed_module_returns_2_and_findings_return_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bericht.html"
            with mock.patch.object(leitstand, "pii", side_effect=RuntimeError("fehlt")):
                self.assertEqual(main(["--scan", tmp, "--out", str(out)]), 2)
            self.assertIn("NICHT GEPRÜFT", out.read_text(encoding="utf-8"))
            hit = [finding("DSGVO", "HOCH", "a.txt:1", "IBAN: DE****00")]
            with mock.patch.object(leitstand, "pii", return_value=hit):
                self.assertEqual(main(["--scan", tmp, "--out", str(out)]), 1)

    def test_pii_prefers_binary_and_shows_only_basename(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            exe = "dsgvo-pii-sentinel.exe" if sys.platform == "win32" else "dsgvo-pii-sentinel"
            fake_bin = leitstand.ROOT / "12-dsgvo-pii-sentinel" / "target" / "release" / exe
            real_exists = fake_bin.exists()
            fake_bin.parent.mkdir(parents=True, exist_ok=True)
            fake_bin.touch()

            def fake_run(cmd, ok=(0,)):
                out_path = Path(cmd[cmd.index("--output") + 1])
                out_path.write_text(json.dumps([
                    {"file": str(target / "geheim-ordner" / "kunde.txt"),
                     "line": 2, "kind": "SteuerId", "redacted": "*********19"}
                ]), encoding="utf-8")

            try:
                with mock.patch.object(leitstand.shutil, "which", return_value=None), \
                        mock.patch.object(leitstand, "run", side_effect=fake_run):
                    res = leitstand.pii(target)
                self.assertEqual(res[0]["object"], "kunde.txt:2")
                self.assertIn("Steuer-ID:", res[0]["detail"])
                self.assertNotIn("geheim-ordner", res[0]["object"])
            finally:
                if not real_exists:
                    fake_bin.unlink()

    def test_ad_uses_fresh_temp_output_dir(self):
        with mock.patch.object(leitstand.shutil, "which", return_value="powershell"), \
                mock.patch.object(leitstand, "run") as fake:
            def write_csv(cmd, ok=(0,)):
                out_dir = Path(cmd[cmd.index("-OutputDir") + 1])
                self.assertTrue(str(out_dir).startswith(tempfile.gettempdir()))
                (out_dir / "audit.csv").write_text(
                    '"Pruefung";"Schwere";"Objekt";"Detail"\n"T";"Hoch";"u1";"D"\n',
                    encoding="utf-8-sig")
            fake.side_effect = write_csv
            res = leitstand.ad(demo=True)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["severity"], "HOCH")


if __name__ == "__main__":
    unittest.main()
