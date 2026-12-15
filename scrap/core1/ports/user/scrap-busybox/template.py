pkgname = "scrap-busybox"
pkgver = "1.37.0"
pkgrel = 0
archs = ["x86_64"]
hostmakedepends = ["bash", "gmake"]
makedepends = ["linux-headers", "linux-pam-devel"]
pkgdesc = "BusyBox utilities for the SCRAP offline console"
license = "GPL-2.0-only"
url = "https://busybox.net"
source = f"{url}/downloads/busybox-{pkgver}.tar.bz2"
sha256 = "3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4"
hardening = ["!cfi", "!vis"]
# The reduced applet set is exercised in the SCRAP boot test.
options = ["!lto", "!check"]


def build(self):
    # The first byte holds a newline and is not available to fgets.
    path = self.cwd / "scripts/basic/split-include.c"
    path.write_text(path.read_text().replace("fgets(line+1, buffer_size,", "fgets(line+1, buffer_size - 1,"))

    args = [
        "CC=clang", "HOSTCC=clang", "AR=llvm-ar", "LD=ld.lld", "LDFLAGS=",
        "NM=llvm-nm", "STRIP=llvm-strip", "SKIP_STRIP=y",
        "HOSTCFLAGS=-O2 -std=gnu17", "CFLAGS=-Os -std=gnu17",
    ]
    self.do("gmake", *args, "allnoconfig")
    file = self.cwd / ".config"
    opts = (self.files_path / "allno.config").read_text().splitlines()
    values = {l.split("=")[0]: l for l in opts}
    lines = file.read_text().splitlines()
    for i, line in enumerate(lines):
        name = line.removeprefix("# ").split("=")[0].split(" ")[0]
        if name in values:
            lines[i] = values[name]
    file.write_text("\n".join(lines) + "\n")
    self.do("sh", "-c", 'yes "" | gmake "$@" oldconfig', "sh", *args)
    self.do("gmake", "-j" + str(self.make_jobs), *args, "busybox")


def install(self):
    self.install_bin("busybox")
    self.install_file(".config", "usr/share/scrap-busybox", name="config")
