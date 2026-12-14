pkgname = "scrap-proxy"
pkgver = "20261213"
pkgrel = 3
archs = ["x86_64"]
makedepends = ["dinit-chimera"]
depends = ["mihomo", "iproute2", "opendoas"]
pkgdesc = "Optional local proxy service for SCRAP"
license = "0BSD"
url = "https://chimera-linux.org"
options = ["etcfiles"]


def install(self):
    f = self.files_path
    self.install_bin(f / "g15-proxy")
    self.install_service(f / "proxy.service", name="g15-mihomo")
    self.install_sysusers(f / "sysusers.conf")
    self.install_file(f / "tun.conf", "usr/lib/modules-load.d", name="scrap-proxy.conf")
    self.install_license(f / "LICENSE")
