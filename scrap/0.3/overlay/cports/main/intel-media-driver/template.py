pkgname = "intel-media-driver"
pkgver = "26.3.0"
pkgrel = 5511
# doesn't build elsewhere
archs = ["x86_64"]
build_style = "cmake"
configure_args = [
    # Tiger Lake-H, Gen12 LP. Do not build other platform back ends.
    "-DGEN12=ON",
    "-DGEN12_TGLLP=ON",
    *[f"-D{gen}=OFF" for gen in (
        "GEN8", "GEN9", "GEN11", "GEN12_DG1", "GEN12_RKL",
        "GEN12_ADLS", "GEN12_ADLP", "GEN12_ADLN", "Xe_M",
        "MTL", "ARL", "BMG", "LNL", "NVL", "CRI", "PTL",
    )],
    "-DENABLE_KERNELS=ON",
    "-DENABLE_NONFREE_KERNELS=OFF",
    "-DCMAKE_POLICY_VERSION_MINIMUM=3.5",
    "-DINSTALL_DRIVER_SYSCONF=OFF",
    "-DMEDIA_BUILD_FATAL_WARNINGS=OFF",
]
hostmakedepends = [
    "cmake",
    "ninja",
    "pkgconf",
]
makedepends = [
    "intel-gmmlib-devel",
    "libpciaccess-devel",
    "libva-devel",
    "libx11-devel",
    "linux-headers",
]
pkgdesc = "Intel Media Driver for VAAPI"
license = "BSD-3-Clause"
url = "https://github.com/intel/media-driver"
source = f"{url}/archive/refs/tags/intel-media-{pkgver}.tar.gz"
sha256 = "ceeb7a5914953bc03c93daa1251ab41f1e5706bfc272dac3d4d4443a20689002"
# INT: crashes during certain vaapi decode (twitch.tv?)
hardening = ["vis", "!cfi", "!int"]


def post_install(self):
    self.install_license("LICENSE.md")


@split("devel")
def _(self):
    return self.default_devel()
