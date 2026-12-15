#!/usr/bin/env python3
"""Cold-boot the locked kernel in QEMU twice. Only a new disposable disk is attached."""
import argparse
import os
from pathlib import Path
import secrets
import select
import subprocess as sp
import sys
import tempfile
import time
import uuid

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build


def disk(work, password, fsid):
    root = work / "disk"
    home = root / "var/lib/scrap-core/home"
    home.mkdir(parents=True)
    (home.parent / "enabled").touch()
    (root / "etc").mkdir()
    shadow = root / "etc/shadow"
    encoded = sp.check_output(["openssl", "passwd", "-6", "-stdin"], input=password + b"\n").strip()
    shadow.write_bytes(b"root:!:20000::::::\nscrap:" + encoded + b":20000:0:99999:7:::\n")
    shadow.chmod(0o600)
    with (work / "disk.raw").open("xb") as file:
        file.truncate(128 * 1024**2)
    sp.run(["mkfs.ext4", "-qF", "-U", fsid, "-d", root, work / "disk.raw"], check=True)
    commands = b""
    for path, uid in [("/etc/shadow", 0), ("/var/lib/scrap-core/home", 1000)]:
        for field in ["uid", "gid"]:
            commands += f"set_inode_field {path} {field} {uid}\n".encode()
    sp.run(["debugfs", "-w", "-f", "-", work / "disk.raw"], input=commands, check=True,
           stdout=sp.DEVNULL, stderr=sp.DEVNULL)


def boot(work, password, first):
    kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
    args = ["qemu-system-x86_64", "-machine", "q35", "-smp", "2", "-m", "1536",
            "-accel", "kvm" if kvm else "tcg", "-cpu", "host" if kvm else "max",
            "-net", "none", "-monitor", "none", "-display", "none", "-serial", "stdio",
            "-no-reboot", "-drive", "file=disk.raw,if=none,id=data,format=raw",
            "-device", "nvme,drive=data,serial=TEST", "-kernel", "vmlinuz", "-initrd", "initrd",
            "-append", "rdinit=/init console=tty0 console=ttyS0,115200 loglevel=4"]
    vm = sp.Popen(args, cwd=work, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.STDOUT)
    buf = bytearray()

    def wait(token):
        deadline = time.monotonic() + 60
        while token not in buf:
            if vm.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError(f"console did not reach {token!r}")
            if select.select([vm.stdout], [], [], 0.2)[0]:
                buf.extend(os.read(vm.stdout.fileno(), 8192))
        del buf[:buf.index(token) + len(token)]

    def line(value):
        time.sleep(0.15)
        vm.stdin.write(value + b"\n")
        vm.stdin.flush()

    try:
        wait(b"login: ")
        if first:
            line(b"scrap")
            wait(b"assword:")
            line(b"deliberately-incorrect")
            wait(b"incorrect")
            wait(b"login: ")
        line(b"scrap")
        wait(b"assword:")
        line(password)
        wait(b"tty1 offline")
        line(b"core-info")
        wait(b"Core origins: 19")
        wait(b"User runtime: /run/user/1000")
        wait(b"Tool root is offline.")
        line(b"test $(id -u) = 1000 && test ! -r /etc/shadow && test ! -x /state && echo LO''GIN_OK")
        wait(b"LOGIN_OK")
        if first:
            line(b"echo before > a && cp a b && diff a b && echo WR''ITE_OK")
            wait(b"WRITE_OK")
            line(b"vi b")
            time.sleep(0.8)
            for keys in (b"iupdated-", b"\x1b", b":wq\r"):
                vm.stdin.write(keys)
                vm.stdin.flush()
                time.sleep(0.35)
            time.sleep(0.6)
        line(b"grep -qx before a && grep -qx updated-before b && echo ED''IT_OK")
        wait(b"EDIT_OK")
        line(b"reboot" if first else b"poweroff")
        wait(b"password:")
        line(password)
        wait(b"Issuing shutdown via kernel")
        if vm.wait(timeout=20) != 0:
            raise RuntimeError("QEMU abnormal exit")
    finally:
        vm.kill()
        vm.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, default=Path("/"))
    parser.add_argument("--apk", default="apk")
    args = parser.parse_args()
    fsid = str(uuid.uuid4())
    password = secrets.token_hex(12).encode()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        disk(work, password, fsid)
        for name, data in build.assemble(args.stock, fsid, 1000, 1000, args.apk).items():
            (work / name).write_bytes(data)
        boot(work, password, True)
        print("PASS | no blackbox, wrong and correct login, edit, diff, reboot", flush=True)
        boot(work, password, False)
        print("PASS | offline persistence, shutdown")
