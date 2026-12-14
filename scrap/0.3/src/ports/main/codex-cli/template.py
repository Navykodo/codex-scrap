pkgname = "codex-cli"
pkgver = "0.177.3"
pkgrel = 3
archs = ["x86_64"]
build_style = "cargo"
make_dir = "codex-rs"
make_env = {
    "CARGO_PROFILE_RELEASE_LTO": "false",
    "CARGO_PROFILE_RELEASE_DEBUG": "0",
    "CARGO_PROFILE_RELEASE_CODEGEN_UNITS": "16",
    "CARGO_PROFILE_RELEASE_OPT_LEVEL": "1",
    "OPENSSL_NO_VENDOR": "1",
}
make_build_args = ["--locked", "-p", "codex-cli", "--bin", "codex"]
hostmakedepends = ["cargo-auditable", "cmake", "git", "llvm23-clang-libs", "perl", "pkgconf", "protobuf-protoc"]
makedepends = ["alsa-lib-devel", "dbus-devel", "libcap-devel", "libseccomp-devel", "openssl3-devel", "rust-std", "sqlite-devel", "wayland-devel", "zstd-devel", "oniguruma-devel"]
depends = ["git", "ca-certificates", "bubblewrap"]
pkgdesc = "OpenAI Codex CLI for musl"
license = "Apache-2.0"
url = "https://github.com/openai/codex"
_v8 = "90a65f887a0c0f048f3784afbcb320b373c8a2e0"
_url = f"{url}/releases/download/rusty-v8-v152.2.0"
_lib = "librusty_v8_ptrcomp_sandbox_release_x86_64-unknown-linux-musl.a.gz"
_rs = "src_binding_ptrcomp_sandbox_release_x86_64-unknown-linux-musl.rs"
source = [
    f"{url}/archive/refs/tags/rust-v{pkgver}.tar.gz",
    f"https://github.com/openai-oss-forks/rusty_v8/archive/{_v8}.tar.gz",
    f"{_url}/{_lib}",
    f"{_url}/{_rs}",
]
sha256 = [
    "dbdb81e2aedd59ed9e0fdcef95455e7a678eab42126622d42b7014291a590678",
    "b0b188d1f1d851abd78337818a28a15e84f143b082ce966976e9206617684373",
    "2f2679773a12576dc6b89b0f7d70e8190e5aea8a57f8f6364efaffdd1497d0e7",
    "3e4d5fecdbe0f98a6017e69d7ca82519a77fb032c5eb5e4cdbecdd3e2ec519d5",
]
options = ["!lto", "!debug"]

def extract(self):
    # Codex CI uses these two checked artifacts for musl. No Chromium checkout.
    self.do("tar", "-xf", self.chroot_sources_path / f"rust-v{pkgver}.tar.gz", "--strip-components=1")
    self.do("tar", "-xf", self.chroot_sources_path / f"{_v8}.tar.gz")
    for item in (_lib, _rs):
        self.do("cp", self.chroot_sources_path / item, ".")


def prepare(self):
    d = self.cwd / "codex-rs"
    manifest = d / "Cargo.toml"
    lock = d / "Cargo.lock"
    old = 'v8 = { git = "https://github.com/openai-oss-forks/rusty_v8.git", rev = "' + _v8 + '" }'
    manifest.write_text(manifest.read_text().replace(old, 'v8 = { path = "../rusty_v8-' + _v8 + '" }'))
    lock.write_text("".join(row for row in lock.read_text().splitlines(True) if not row.startswith('source = "git+https://github.com/openai-oss-forks/rusty_v8.git?')))
    self.cargo.vendor()


def build(self):
    self.cargo.build(env={
        "RUSTY_V8_ARCHIVE": str(self.chroot_cwd / _lib),
        "RUSTY_V8_SRC_BINDING_PATH": str(self.chroot_cwd / _rs),
        "RUSTY_V8_ARCHIVE_SHA256": sha256[2],
    })


def check(self):
    from cbuild.util import cargo
    self.do(cargo.target_path(self, "codex", base_path="codex-rs/target"), "--version")

def install(self):
    from cbuild.util import cargo
    self.install_bin(cargo.target_path(self, "codex", base_path="codex-rs/target"))
    self.install_file(self.files_path / "LICENSE", "usr/share/codex-cli")
