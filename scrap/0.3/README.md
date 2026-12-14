# SCRAP 0.3 源码补发

这是 Dell G15 5511 版的源代码和配方。原 ISO 的 SHA-256 为 `bba514b03aed81c931d5818cb6148c7c1bdf28a5eea0a167a7e94223a32f131b`。源码归档独立于安装器，读代码和解包都不需要管理员权限。

## 从想改的地方开始

| 要改什么 | 先看这里 |
| --- | --- |
| 直接安装哪些包 | [选包清单](src/world)和[组件说明](src/COMPONENTS.zh-CN.md) |
| 顶栏、音量、电源和菜单 | [原版桌面](src/ports/user/scrap-session/files/)和[随后修订的 r5](updates/scrap-session-20261213-r5/user/scrap-session/files/) |
| 快捷键和合成器 | [dwl 配置](src/ports/main/dwl/files/config.h)和[构建配方](src/ports/main/dwl/template.py) |
| 无线、显卡、散热 | [硬件说明](src/HARDWARE.zh-CN.md)、[内核配置](src/linux-g15.config)、[内核补丁](overlay/cports/main/linux-g15/)和[固件选择](src/firmware.py) |
| 启动和安装 | [GRUB](src/grub.cfg)、[Live 脚本](src/live/)和[制盘入口](src/build-image) |
| 代理和助手 | [Mihomo](src/ports/main/mihomo/)、[Codex](src/ports/main/codex-cli/)和[硬盘更新](updates/) |
| 怎么改包、构建和回退 | [维修手册](src/ports/user/scrap-session/files/MANUAL.zh-CN.md)、[原版构建记录](src/REBUILD.zh-CN.md)及[设计原则](SCRAP.md) |

## 怎样对照版本

[包清单](audit/packages.tsv)列出 737 个 APK 的版本、许可、摘要和来源。[源码索引](audit/source-index.tsv)按 398 个源包归类。recipe_path 从本目录算起。383 个上游目录保留对应提交的配方、补丁与附属文件，15 个本地项目保留定制逻辑。另查 [Live 引导环境](audit/bootstrap.tsv)，其中有 6 个源包的提交与硬盘版本不同。用于制作 EFI 的 Ubuntu GRUB 另附源码、发行补丁和 dsc。

[原料表](audit/inputs.tsv)按 SHA-256 去重。owners 列关联源包，bundle 和 path 给出分包及包内路径。[锁定清单](audit/pins.tsv)将每个配方绑定到使用的原料。没有外部源码包的项目直接看脚本、配置或依赖列表。Chimera 配方遵循[原许可](CPORTS-LICENSE.md)，其他项目保留各自的许可。

[下载源码分包](https://github.com/Navykodo/codex-scrap/releases/tag/scrap-0.3-sources)。需要离线保留时，下载所有 tar 和 SHA256SUMS。可以用标准 tar 查看或解开任意一个分包。内层压缩包保留原始字节，开发者可单独验算。GitHub 自动生成的 Source code 只包含 Git 文件。

## 原版、更新和公开边界

- 原版配方保留当时的版本。updates 另列 scrap-codex r4、scrap-session r5 和 codex-code-mode-host r0。辅助程序复用 Codex 的源码、锁文件和 vendor。此处没有推断戴尔之后的本地改动。
- 构建机用户名以 builder 示范，配对网段以文档保留地址 192.0.2.0/24 示范。个人配置、代理节点、配对公钥、登录信息、主机密钥与签名私钥均未提供。重建时需自己准备，远程服务保持单一来源地址和公钥验证限制。
- 原版文档记录了当时私有构建机的目录布局。公开树没有个人 ISO、APK 仓库、工具链二进制缓存和设备日志。请在工作副本中按构建记录准备 cports 沙盒，改完通过 APK 安装。不要直接运行硬盘安装脚本来查看源码。
- [27 个固件和微码文件](audit/firmware-licenses.tsv)逐项记录了来源、用途、摘要及机内许可位置。二进制固件不计作开源源码。Noto CJK 输入为字体数据，ripgrep 的第二个归档用于预生成文档。原版 CLI 未链接 V8，后续辅助程序使用上游预编译静态库。另附 rusty_v8 指定提交的 V8 主源码，未证明能从它逐字节重建静态库。
- 源码覆盖配方列明的输入，另附 Codex、Mihomo、Mesa 的依赖归档和 6 个 Rust 项目的锁定依赖。完整离线重编、所有间接构建依赖和在线服务不在本次验证范围内。
