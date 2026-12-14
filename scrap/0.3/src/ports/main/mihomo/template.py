pkgname = "mihomo"
pkgver = "1.19.35"
pkgrel = 3
archs = ["x86_64"]
build_style = "go"
make_build_args = [
    f"-ldflags=-s -w -buildid= -X github.com/metacubex/mihomo/constant.Version=v{pkgver}",
    ".",
]
hostmakedepends = ["go"]
depends = ["ca-certificates"]
go_build_tags = ["with_gvisor"]
pkgdesc = "Rule-based proxy core for SCRAP"
license = "GPL-3.0-only"
url = "https://github.com/MetaCubeX/mihomo"
source = f"{url}/archive/refs/tags/v{pkgver}.tar.gz"
sha256 = "e12ba99db5c0d551c32d1701e86e06827942c2e87e675570cdcffacc08fa5647"
env = {"CGO_ENABLED": "0", "GOTOOLCHAIN": "local"}
options = ["!strip", "!debug", "!lto", "!lintstatic", "!scanshlibs", "!scanrundeps"]

def check(self):
    self.do("./build/mihomo", "-v")
    self.do("./build/mihomo", "-d", "/tmp", "-t")

def post_install(self):
    self.install_file(self.files_path / "LICENSE", "usr/share/mihomo")
