"""Local checks. No root privileges, real disks, GitHub or network required."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import deploy

UUID = "641c4ca4-0e91-4006-9553-6851cc7c682a"


class Release(unittest.TestCase):
    def test_sources(self):
        assigned = set()
        for row in (build.HERE / "inputs.tsv").read_text().splitlines():
            origin, sha, name = row.split("\t")
            self.assertRegex(sha, "^[0-9a-f]{64}$")
            self.assertTrue(name.startswith("usr/"))
            self.assertNotIn("..", Path(name).parts)
            assigned.add(origin)
        self.assertEqual(len(assigned), 15)
        assigned.update(["scrap-busybox", "scrap-init", "scrap-box", "scrap-balance"])
        self.assertEqual(sorted(assigned), (build.HERE / "origins").read_text().splitlines())
        for line in (build.HERE / "payload.sha256").read_text().splitlines():
            digest, path = line.split()
            build.checked(build.HERE / path, digest)

    def test_shell(self):
        for path in build.HERE.rglob("*"):
            if path.is_file() and os.access(path, os.X_OK) and path.read_bytes().startswith(b"#!/bin/sh"):
                subprocess.run(["/bin/sh", "-n", path], check=True)

    def test_protect_foreign_menu(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.cfg"
            with patch.object(deploy, "CUSTOM", path):
                self.assertIsNone(deploy.active(UUID))
                text = deploy.menu(UUID, "0" * 16)
                deploy.atomic(path, text.encode())
                self.assertEqual(deploy.active(UUID), "0" * 16)
                self.assertNotIn("set default", text)
                self.assertNotIn("savedefault", text)
                for addition in ("# my change\n", "menuentry 'other' {}\n"):
                    path.write_text(text + addition)
                    with self.assertRaises(ValueError):
                        deploy.active(UUID)
                    self.assertEqual(path.read_text(), text + addition)
                path.unlink()
                path.symlink_to("missing")
                with self.assertRaises(ValueError):
                    deploy.active(UUID)

    def test_untrusted_identifier(self):
        for value in ("", "..", "a" * 17, "a" * 15 + "\n", "a" * 15 + "/"):
            with self.assertRaises(ValueError):
                deploy.menu(UUID, value)
        with self.assertRaises(ValueError):
            deploy.menu("abc\nboot", "0" * 16)

    def test_content_address(self):
        data = {"vmlinuz": b"kernel", "initrd": b"boot", "files.sha256": b"index"}
        version = deploy.version_of(data)
        for key in data:
            self.assertNotEqual(deploy.version_of({**data, key: b"changed"}), version)

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "input"
            file.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                build.checked(file, build.digest(b"right"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
