#!/usr/bin/env python3
"""Assemble an offline console from the installed SCRAP 0.3 files and one signed APK."""
import argparse
import gzip
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import tempfile
from uuid import UUID

HERE = Path(__file__).resolve().parent
KERNEL = "6.18.66-1-g15"
APPLETS = """[ [[ blkid chroot chvt clear cpio cut df dmesg du findfs free fsync
getty gunzip gzip insmod killall less login losetup lsmod mdev mknod mktemp mount
mountpoint nice openvt patch ps readlink realpath setpriv setsid sha256sum sort
stat swapoff tar tee test timeout umount usleep vi wc whoami""".split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"SHA-256 不匹配，保留原系统，先查明版本差异 {path}")
    return data


def inputs(stock):
    for line in (HERE / "inputs.tsv").read_text().splitlines():
        origin, expected, name = line.split("\t")
        src = stock / name
        if not src.is_file() and "/apk-dist/" in name:
            if "/boot/" in name:
                src = stock / "boot" / src.name
            else:
                src = stock / name.replace("/apk-dist/", "/")
        yield origin, name, checked(src, expected)


def busybox(apk):
    for line in (HERE / "payload.sha256").read_text().splitlines():
        expected, name = line.split()
        checked(HERE / name, expected)
    with tempfile.TemporaryDirectory() as work:
        payload = HERE / "payload"
        package, = payload.glob("*.apk")
        subprocess.run([apk, "--no-network", "--keys-dir", payload, "extract",
                        "--no-chown", "--destination", work, package], check=True)
        return (Path(work) / "usr/bin/busybox").read_bytes()


class Archive:
    """Linux newc, stable order, root ownership, no timestamps from the build host."""

    def __init__(self):
        self.entries = {}

    def add(self, name, data=b"", mode=0o644, kind=stat.S_IFREG):
        for parent in Path(name).parents:
            if str(parent) != ".":
                self.entries.setdefault(str(parent), (stat.S_IFDIR | 0o755, b""))
        self.entries[name] = (kind | mode, data)

    def link(self, name, target):
        self.add(name, target.encode(), 0o777, stat.S_IFLNK)

    def render(self):
        out = bytearray()
        items = sorted(self.entries.items()) + [("TRAILER!!!", (0, b""))]
        for ino, (path, (mode, data)) in enumerate(items, 1):
            name = path.encode() + b"\0"
            fields = [ino, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name), 0]
            out.extend(b"070701" + b"".join(b"%08x" % x for x in fields) + name)
            out.extend(bytes(-len(out) % 4))
            out.extend(data)
            out.extend(bytes(-len(out) % 4))
        out.extend(bytes(-len(out) % 512))
        return bytes(out)


def assemble(stock, uuid, uid, gid, apk="apk"):
    if min(uid, gid) < 1000 or max(uid, gid) >= 65534:
        raise ValueError("仅支持普通 scrap 账户")
    root, early = Archive(), Archive()
    for d in "dev proc sys run tmp root etc usr/lib home/scrap var/log var/lib opt/blackbox state/disk".split():
        root.add(d, mode=0o700 if d == "root" else 0o755, kind=stat.S_IFDIR)
    root.add("state", mode=0o700, kind=stat.S_IFDIR)
    for d in ("bin", "sbin"):
        root.link(d, "usr/bin")
    root.link("lib", "usr/lib")
    root.link("lib64", "usr/lib")
    root.link("usr/sbin", "bin")
    root.link("usr/lib/ld-musl-x86_64.so.1", "libc.so")
    origins = {"scrap-init", "scrap-box", "scrap-busybox", "scrap-balance"}
    for origin, name, data in inputs(stock):
        origins.add(origin)
        if name.endswith("/vmlinuz-" + KERNEL):
            kernel = data
        elif name.endswith(".ko.zst"):
            ko = subprocess.check_output(["zstd", "-dc"], input=data)
            root.add("usr/lib/" + Path(name).stem, ko)
        elif origin == "firmware-g15":
            early.add("kernel/x86/microcode/GenuineIntel.bin", data)
        else:
            mode = 0o755 if name.startswith("usr/bin/") or name == "usr/lib/libc.so" else 0o644
            if name in ("usr/bin/doas", "usr/bin/unix_chkpwd"):
                mode = 0o4755
            root.add(name, data, mode)
    if sorted(origins) != (HERE / "origins").read_text().splitlines():
        raise ValueError("来源清单与构建输入不符")
    root.add("usr/bin/busybox", busybox(apk), 0o755)
    for tool in APPLETS:
        root.link("usr/bin/" + tool, "busybox")
    for file in (HERE / "system").rglob("*"):
        if file.is_file():
            name = str(file.relative_to(HERE / "system"))
            mode = 0o755 if name == "init" or name.startswith("usr/") else 0o644
            root.add(name, file.read_bytes(), 0o400 if name == "etc/doas.conf" else mode)
    root.add("etc/scrap.origins", (HERE / "origins").read_bytes())
    root.add("etc/scrap.uuid", (str(UUID(uuid)) + "\n").encode())
    root.add("etc/passwd", ("root:!:0:0:root:/root:/bin/sh\n"
                           f"scrap:x:{uid}:{gid}:SCRAP:/home/scrap:/bin/sh\n"
                           "nobody:!:65534:65534:nobody:/:/bin/false\n").encode())
    root.add("etc/group", ("root:x:0:\nwheel:x:2:scrap\ntty:x:5:\n"
                          f"scrap:x:{gid}:\nnobody:x:65534:\n").encode())
    root.add("etc/shadow", mode=0)
    root.add("etc/shells", b"/bin/sh\n/usr/bin/sh\n")
    root.add("etc/securetty", b"")
    manifest = "".join(f"{m:06o} {digest(d)} /{p}\n"
                       for p, (m, d) in sorted(root.entries.items()))
    return {"vmlinuz": kernel, "initrd": early.render() + gzip.compress(root.render(), compresslevel=9, mtime=0),
            "files.sha256": manifest.encode()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, default=Path("/"))
    parser.add_argument("--apk", default="apk")
    parser.add_argument("--uuid", required=True)
    parser.add_argument("--uid", type=int, default=1000)
    parser.add_argument("--gid", type=int, default=1000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = assemble(args.stock, args.uuid, args.uid, args.gid, args.apk)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in result.items():
        (args.output / name).write_bytes(data)
        print(digest(data), args.output / name)
