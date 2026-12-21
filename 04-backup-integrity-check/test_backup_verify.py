import json
import tempfile
import unittest
from pathlib import Path

from backup_verify import create_manifest, verify_manifest


class BackupVerifyTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.target = self.root / "backup"
        self.target.mkdir()
        self.manifest = self.root / "manifest.json"

    def tearDown(self):
        self.tempdir.cleanup()

    def test_clean_modified_missing_added_and_corrupt_manifest(self):
        (self.target / "a.txt").write_text("one", encoding="utf-8")
        self.assertEqual(create_manifest(self.target, self.manifest), 0)
        self.assertEqual(verify_manifest(self.target, self.manifest), 0)

        (self.target / "a.txt").write_text("two", encoding="utf-8")
        self.assertEqual(verify_manifest(self.target, self.manifest), 1)

        (self.target / "a.txt").unlink()
        self.assertEqual(verify_manifest(self.target, self.manifest), 1)

        (self.target / "new.txt").write_text("new", encoding="utf-8")
        self.assertEqual(verify_manifest(self.target, self.manifest), 1)

        self.manifest.write_text("{broken", encoding="utf-8")
        self.assertEqual(verify_manifest(self.target, self.manifest), 2)

    def test_wrong_algorithm_is_rejected(self):
        (self.target / "a.txt").write_text("one", encoding="utf-8")
        self.manifest.write_text(
            json.dumps({"algorithm": "md5", "files": {}}), encoding="utf-8"
        )
        self.assertEqual(verify_manifest(self.target, self.manifest), 2)

    def test_symlinks_are_not_hashed(self):
        (self.target / "real.txt").write_text("real", encoding="utf-8")
        (self.target / "link.txt").symlink_to(self.target / "real.txt")
        self.assertEqual(create_manifest(self.target, self.manifest), 0)
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        self.assertNotIn("link.txt", data["files"])
        self.assertEqual(verify_manifest(self.target, self.manifest), 0)


    def test_malformed_manifest_schema_returns_two(self):
        (self.target / "a.txt").write_text("one", encoding="utf-8")
        bad_payloads = [
            "[]",
            json.dumps({"algorithm": "sha256"}),
            json.dumps({"algorithm": "sha256", "files": []}),
            json.dumps({"algorithm": "sha256", "files": "oops"}),
            json.dumps({"algorithm": "sha256", "files": {"a.txt": 123}}),
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                self.manifest.write_text(payload, encoding="utf-8")
                self.assertEqual(verify_manifest(self.target, self.manifest), 2)


if __name__ == "__main__":
    unittest.main()
