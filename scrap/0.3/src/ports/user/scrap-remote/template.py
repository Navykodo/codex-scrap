pkgname = "scrap-remote"
pkgver = "20261213"
pkgrel = 3
archs = ["x86_64"]
makedepends = ["dinit-chimera"]
depends = ["openssh", "iproute2"]
pkgdesc = "Optional paired workstation access for SCRAP"
license = "0BSD"
url = "https://chimera-linux.org"
options = ["etcfiles"]


def install(self):
    f = self.files_path
    for exe in ("g15-ssh-status", "g15-remote"):
        self.install_bin(f / exe)
    self.install_service(f / "remote.service", name="g15-remote")
    self.install_file(f / "95-g15-remote", "usr/lib/dhcpcd-hooks", mode=0o755)
    self.install_file(f / "desktop.pub", "usr/share/g15")
    self.install_license(f / "LICENSE")
