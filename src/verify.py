"""Verify the shell header, show the embedded archive and check the test sources."""
from pathlib import Path
import hashlib
import io
import tarfile

root = Path(__file__).resolve().parents[1]
bundle = (root / "fix").read_bytes()
start = bundle.index(b"\nkeys/\0") + 1
payload = bundle[start:]
assert hashlib.sha256(bundle).hexdigest() == "6f0b15a3464dcfa30867aebe1bc5dab805e3f501476cf41bcca7310bf56c2993"
header = (root / "src/fix.in").read_bytes()
header = header.replace(b"@SIZE@", str(len(payload)).encode())
header = header.replace(b"@HASH@", hashlib.sha256(payload).hexdigest().encode())
assert bundle[:start] == header
with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as archive:
    for entry in archive:
        if entry.isdir():
            continue
        assert entry.isfile()
        data = archive.extractfile(entry).read()
        if entry.name in {"check", "probe.py"}:
            assert data == (root / "src" / entry.name).read_bytes()
        print(hashlib.sha256(data).hexdigest(), entry.name)
