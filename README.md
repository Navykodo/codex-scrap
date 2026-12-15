# codex-scrap

**当前版本 · [SCRAP Core 1，第一台机床](scrap/core1/)**

在原有 Dell G15 5511 上并行试用。保留 0.3 默认启动，离线本体只进终端，用 `box` 打开开发环境。查看[安装和回退](scrap/core1/README.md)、[交接给 Codex](scrap/core1/AGENTS.md)或[从开机追到源码](scrap/core1/MAINTAIN.md)。下面的 0.3 源码和热修继续单独维护。

## SCRAP 0.3

SCRAP 的[可编辑源码](scrap/0.3/)、[完整源码分包](https://github.com/Navykodo/codex-scrap/releases/tag/scrap-0.3-sources)和[后续制盘流程](scrap/next/)都在这里。下方保留[原来的 Codex 热修](#在戴尔上安装)。两件事可以单独进行。

## 取回 SCRAP 0.3 源码

只想读或修改系统自己的代码，先拉取仓库。下面使用戴尔的 scrap 账号。

```sh
git clone --depth 1 --no-tags https://github.com/Navykodo/codex-scrap.git /home/scrap/codex-scrap
```

已有仓库时用 `git -C /home/scrap/codex-scrap pull --ff-only` 更新。桌面和安装器直接看 [源码导航](scrap/0.3/)。要查某个 APK、只下载合成器的上游源码，或保存整个发行版的源码，分别使用下面三条命令。

```sh
python3 /home/scrap/codex-scrap/sources.py scrap-session --list
python3 /home/scrap/codex-scrap/sources.py dwl
python3 /home/scrap/codex-scrap/sources.py --all
```

普通用户即可运行。默认保存到 /home/scrap/SCRAP-sources/0.3，整套约 3.87 GB。每份文件都核对 SHA-256，重跑时复用校验通过的副本。有修改的文件会保留原样，想重新下载可以用 `--output /home/scrap/SCRAP-clean` 指定新目录。

按包下载会在分包里读取需要的字节，返回原始压缩包，同时打印可编辑的配方路径。已有整套分包时自动从本地读取。镜像已挂载在 /mnt/scrap 时，可用 `python3 /home/scrap/codex-scrap/sources.py dwl --media /mnt/scrap/sources` 离线读取。脚本不会安装软件、改系统配置或覆盖个人修改。

| 分包 | 用途 |
| --- | --- |
| scrap.tar | 先打开这里。包含系统代码、配置、配方、补丁、索引和三次独立的硬盘更新 |
| base.tar | 基础系统、桌面和其余上游源码，包括 dwl、foot、PipeWire |
| kernel-llvm-mesa.tar | Linux、LLVM、Mesa、Intel 媒体驱动 |
| development.tar | Codex、Mihomo、依赖归档、V8 主源码、cports 基线及配方用到的预编译输入 |
| firefox.tar | Firefox 源码 |
| fonts.tar | Noto CJK 字体数据 |

与私人 ISO 相分离的公开源码使用示例用户名及网段，不提供个人配置、代理节点、配对身份或私钥。固件与预编译输入的具体范围见[交付说明](scrap/0.3/#原版更新和公开边界)。GitHub 页面自动提供的 ZIP 只打包 Git 文件。用 `--all` 或 Release 的六个 tar 下载完整分包。

## Codex 执行命令热修

修复 SCRAP 0.3 上 Codex 能聊天、执行命令却提示缺少 `/usr/bin/codex-code-mode-host` 的问题。适用于 x86_64、musl 和 SCRAP 的 `codex-cli 0.177.3-r3`。无需 SSH、重装或重启电脑。

## 在戴尔上安装

从正在使用的 Codex 退出，打开普通终端。可以直接把这一行粘贴进去。

```sh
curl -fsSL https://raw.githubusercontent.com/Navykodo/codex-scrap/main/install.sh | sh
```

脚本从 GitHub 下载约 17 MB，核对 SHA-256，验证 APK 签名，再模拟安装。只有模拟结果恰好新增这一个包，才会调用 `doas`。按提示输入本机登录密码。看到 **离线命令测试通过** 后重新打开 Codex，即可继续用原模型。

想先检查脚本，或保留一份能反复离线使用的副本，可以改用 Git 拉取。

```sh
git clone --depth 1 https://github.com/Navykodo/codex-scrap.git /home/scrap/codex-scrap
sh /home/scrap/codex-scrap/install.sh
```

已经拉取过的电脑只要运行第二行即可重新检查。更新副本可用 `git -C /home/scrap/codex-scrap pull --ff-only`。

如果戴尔无法访问 GitHub，可以在其他电脑上[下载单文件补丁](https://raw.githubusercontent.com/Navykodo/codex-scrap/520204fc84b9a616daa90bfbd5d294c0ccec4b1e/fix)，复制到戴尔的 `/home/scrap/fix`，在普通终端运行下面这条命令。

```sh
test "$(sha256 -q /home/scrap/fix)" = 6f0b15a3464dcfa30867aebe1bc5dab805e3f501476cf41bcca7310bf56c2993 && sh /home/scrap/fix
```

## 它为什么有效

模型目录中的 `code_mode_only` 要求工具调用先经过 Code Mode。原包只装了 Codex 主程序。模型仍能返回文本，但本机缺少负责执行工具调用的进程。补丁增加 `codex-code-mode-host 0.177.3-r0`，由 APK 管理，占用约 52 MiB。无需更改模型、代理、密钥或沙盒权限。

[部署脚本](install.sh)优先使用同目录下的补丁。单文件补丁由[可读的 shell 脚本](src/fix.in)和一个 tar 归档组成。归档包含 APK、索引、本次更新的公钥和离线自检。安装时仅用本次更新的公钥验签，不向 `/etc/apk/keys` 写入密钥。第一次下载的信任来自本仓库和 HTTPS。

[自检](src/probe.py)在[隔离环境](src/check)里启动一个只监听本地回环地址的模拟服务，要求 Codex 用只读沙盒执行 `cat`，核对随机文件的内容是否返回。它不使用个人配置或在线推理服务。已安装时再次运行只做复查。自检失败时保留安装结果，便于排查。

## 检查与回退

```sh
apk info -W /usr/bin/codex-code-mode-host
doas apk --no-network del codex-code-mode-host
```

第一行查询文件归属。仅在决定回退时使用第二行。回退会恢复原来缺少辅助程序的状态。

## 构建与验证

- [cports 配方](src/template.py)使用 [Codex 0.177.3](https://github.com/openai/codex/tree/rust-v0.177.3)、固定提交的 rusty_v8 和上游提供的 x86_64 musl V8 静态库及绑定。Rust 部分从源码构建。发布构建使用 SCRAP 归档的 Cargo vendor 和锁文件，公开配方改用 cports 的 Cargo vendor 步骤获取依赖。构建仓库需已有配套的 SCRAP CLI 包。
- [构建依赖记录](audit/crates.json)取自辅助程序的 `.dep-v0`，包含构建时依赖。[上游许可](LICENSE)、[声明](NOTICE)及[第三方许可](THIRD-PARTY-NOTICES.txt)随仓库提供。
- [测试摘要](audit/vm.txt)来自使用 SCRAP 内核和原版 APK 的离线虚拟机。分别检查了直接启动、菜单启动器、重复安装、实际命令输出和卸载回退。远端模型的可用性需要单独验证。
- 在上面的克隆目录下运行 `python3 /home/scrap/codex-scrap/src/verify.py`，可以核对整个补丁、归档里的测试代码与仓库源码，并列出归档中每个文件的摘要。
