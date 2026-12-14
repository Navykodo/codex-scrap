# SCRAP 0.3 构建与回退

原构建目录是 /home/builder/G15-5511/v0.3。保留上一版 ISO、校验文件、配方、签名包和对应的启动环境。要改版时先做一份独立的工作副本，下面用原目录说明各文件的位置。脚本按自身所在目录定位，运行副本里的脚本即可。不要把原版和试验版的可写目录硬链接起来。个人 ISO、构建缓存、虚拟盘含明文资料。

## 后续版本的交付要求

每张盘的 /sources 必须能离线取出可编辑源码。GitHub 是协作副本。0.3 补发版保留了当年使用的安装脚本，后续制盘使用此工作树的构建入口。构建时先审计签名包和引导环境，再收集源码，制盘后从最终 ISO 读回校验。源码独立于 initrd 和 SSD 安装事务。私人 ISO 仍须保密。

要复用上版源码，先将上版镜像只读挂载到 /mnt/scrap，设置环境变量 `SCRAP_SOURCE_MEDIA=/mnt/scrap/sources` 并导出。构建器只接纳内容与本版锁定清单匹配的输入。用 `SCRAP_SOURCE_CACHE` 选择缓存目录。锁定清单见 /home/builder/G15-5511/v0.3/src/sourcekit/inputs.tsv 和 /home/builder/G15-5511/v0.3/src/sourcekit/pins.tsv。更新源包时核对其准确提交、源码、依赖、许可及每个文件的 SHA-256。第一份表按摘要去重，第二份表将每个配方的 SHA-256 与对应的输入摘要绑定。新增或删除源包、更新模板、调整编译依赖以及更换 GRUB 时须同步维护。不能通过跳过校验来沿用旧版资料。

虚拟 Ventoy 盘使用 ntfs-3g 的 mkntfs、ntfscp 和 ntfscat 处理普通文件，可容纳超过 4 GiB 的单个镜像。实际 Ventoy 数据分区可使用 exFAT 或 NTFS。

## 最短的维护路线

只改目录默认程序，在自己的账号里改 MIME 设置即可。改音量规则只需要重打 scrap-session。改键位才需要重新编译 dwl。改驱动先查固件匹配和内核配置。要改硬盘上的个人代理数据，先保留原文件、所有者和权限，改完重启服务，不必重制镜像。

### 已验证的断网改包练习

构建机已有 cports、已引导的沙盒、签名密钥和缓存。运行下列脚本会生成练习用的两个 APK 和一张模拟 U 盘文件，不接触块设备。

```sh
cd /home/builder/G15-5511/v0.3
/home/builder/G15-5511/v0.3/src/test-rebuild
/home/builder/G15-5511/v0.3/src/mkcheck
```

/home/builder/G15-5511/v0.3/src/test-rebuild 先比对工作副本，再临时将 step 从 5 改到 2、修订号从 3 改到 4。它用独立网络命名空间阻断外网，cbuild 用 -N 关闭远端仓库，-R 指向练习目录内的上游索引副本和 zstd-progs。结束时恢复模板。两个包在 /home/builder/G15-5511/v0.3/build/test/rebuild，正式仓库只选 r3。

下面的命令**仅给已安装的测试虚拟机**使用。先由普通用户在文件管理器里挂载 SCRAPCHECK。以用户名 scraptest 为例，试完 r4 再执行最后一行回退。

```sh
doas apk --no-network add /run/media/scraptest/SCRAPCHECK/scrap-session-20261213-r4.apk
grep '^step=' /usr/bin/g15-menu
doas apk --no-network add /run/media/scraptest/SCRAPCHECK/scrap-session-20261213-r3.apk
```

键盘、顶栏滚轮和声音菜单应一起改变。一次只改这个包。直接安装本地文件可能在 /etc/apk/world 留下包摘要约束，回退后核对实际版本和约束。正式升级时先把新包纳入一致的签名仓库。复制到家目录的配置不随包升级覆盖。

## 从哪个地方动手

- /home/builder/G15-5511/v0.3/src/world 是直接选择。修改版本时同步 /home/builder/G15-5511/v0.3/src/repo.py 中本地包的文件名选择和对应校验条件。软件更新前先用 apk upgrade --simulate 检查影响。
- /home/builder/G15-5511/v0.3/src/ports/user 下的五个包分别管理 G15 硬件、桌面、代理、配对 SSH 和 Codex 启动器。/home/builder/G15-5511/v0.3/src/mkprofile 同步到 desktop 构建树，随后用 cbuild 沙盒构建并签名。模板目录同步会覆盖构建树内同名包，编辑原始输入。
- /home/builder/G15-5511/v0.3/src/ports/main 放 dwl、yambar、mihomo 和 codex-cli。修改后复制完整的相应包目录到下表的构建树，再执行相应的包装命令。顶栏配置的运行版本和 yambar 正向测试样例要一致。测试样例采用随盘配置，因为上游全模块示例引用了已禁用模块。没有另维护 yambar 源码分支。
- /home/builder/G15-5511/v0.3/src/live 包含 init、deploy、account、g15-install。前两项负责内存引导和共用的离线安装事务，后两项负责账号设置及硬盘写入。/home/builder/G15-5511/v0.3/src/grub.cfg 描述启动菜单。
- /home/builder/G15-5511/v0.3/src/personal.py 在打包时读取本机 Codex 配置、配置引用的模型目录、Clash Verge 当前 YAML 和两份数据库。它在无网络沙盒验证 Mihomo，检查节点、组和规则数及关键设置。个人配置改动后要复核这些检查，确认有意的差异。重制前检查 TOML 内没有新增的内联密钥。保持私有目录权限。发布配方不含个人数据、登录私钥、软件包签名私钥或配对公钥。配对公钥单独留在原构建机 /home/builder/G15-5511/v0.3/src/ports/user/scrap-remote/files/desktop.pub 和签名的远程服务包内。

| 构建树 | 命令入口 | cports 包标识符 |
| --- | --- | --- |
| /home/builder/G15-5511/v0.3/build/cports | /home/builder/G15-5511/v0.3/src/cb | main/linux-g15、main/intel-media-driver |
| /home/builder/G15-5511/v0.3/build/graphics | /home/builder/G15-5511/v0.3/src/gfxcb | main/mesa |
| /home/builder/G15-5511/v0.3/build/desktop | /home/builder/G15-5511/v0.3/src/appcb | main/firmware-g15、main/pipewire、main/dwl、main/yambar、user/thunar 和五个配置包 |
| /home/builder/G15-5511/v0.3/build/agents | /home/builder/G15-5511/v0.3/src/agentcb | main/mihomo |
| /home/builder/G15-5511/v0.3/build/rust | /home/builder/G15-5511/v0.3/src/rustcb | main/codex-cli |

上表的命令入口都接受 cbuild 参数。例如重编桌面程序用 `/home/builder/G15-5511/v0.3/src/appcb -f pkg main/dwl main/yambar`。重编代理用 `/home/builder/G15-5511/v0.3/src/agentcb -K -f pkg main/mihomo`。重编 CLI 用 `/home/builder/G15-5511/v0.3/src/rustcb -K -f pkg main/codex-cli`。-K 留下构建依赖，供后续提取元数据。常规 cbuild 会更新沙盒，可访问外网。各树独立，避免内核、图形、Go 和 Rust 互相清理构建依赖。

## 重做镜像

有现成签名包和本地输入时，以下第一条负责选包、制盘和读回检查。第二条在此基础上先重打配置包、建立无联网选件的测试环境，并将源码和配方放进 ISO。按用途选一条即可。两条都会替换当前工作副本的同名产物。

```sh
/home/builder/G15-5511/v0.3/src/build-image
/home/builder/G15-5511/v0.3/src/publish-local
```

1. repo.py 使用本地冻结的 main、user 签名索引和指定的自编 APK。先求解依赖、补齐缺包、分开验证上游与本机签名，再制作只含所选版本的离线仓库，最后仅用这个仓库再求解一次。缺少上游包时需要联网。--plain 从同一清单排除联网选件，无需读取个人配置。
2. mkram 将 Intel 早期微码与未压缩的 newc 初始内存盘串联。APK 本身已经压缩。--plain 只写 /home/builder/G15-5511/v0.3/build/test/plain.initrd。mkboot 提取实际内核供审计。mkiso 先核对随盘源码，再用 GRUB、mtools、dosfstools、xorriso 生成带 UEFI El Torito 目录的 ISO。没有 Secure Boot 签名。
3. audit.py 对照软件清单、签名、内核、每个硬件文件、桌面脚本和个人配置。checkiso.py 从最终 ISO 读回 EFI、内核和两段内存盘。firmware-check.py 独立从原始签名固件包重取文件。clients.py 从最终 APK 解出程序，读取 Rust 的 .dep-v0 和 Go 的模块记录。
4. sources.py 整理构建输入。gather.py 汇总配方，catalog.py 按每个上游包的 repo-commit 从 Git 取出当时的 template.py。sourcekit 按同一提交提取全部配方目录和补丁，并分别检查 Live 的 28 个包。构建器把这些文件和已验证的上游输入打进 /sources，再从 ISO 读回。换版后重新跑虚拟机，更新验证记录并执行 /home/builder/G15-5511/v0.3/src/seal 生成交付文件摘要。旧版测试结果只适用于原摘要。

### 在新构建机上找回输入

- 源码资料在 /home/builder/G15-5511/v0.3/release/sources。先在该目录执行 `sha256sum -c SHA256SUMS`。cports 基线提交是 15b5e27c8f6db92d4966b0a3875387580481bceb。cports-history.bundle 保存 Git 历史，可用 git clone --bare 恢复到 /home/builder/G15-5511/v0.3/build/source/cports.git。按上表分别检出基线，准备 Python、cbuild 所需模块、bubblewrap、rsync、apk-tools、GRUB、cpio、mtools、dosfstools、e2fsprogs、xorriso、isoinfo、zstd、QEMU、OVMF、KVM 和 Ventoy 1.1.19 测试文件。
- 原始输入可从 /home/builder/G15-5511/v0.3/release/recipes/src 复制到 /home/builder/G15-5511/v0.3/src。把 /home/builder/G15-5511/v0.3/release/recipes/overlay 下同名目录里的模板覆盖到相应检出，恢复内核开发包到 linux-g15 的同目录符号链接。按上表补充本地端口，另备本人配对公钥、个人配置和签名信任链。按 Chimera 文档引导各沙盒。新签名身份需要把新公钥加入本地信任并重新签名，不能靠忽略验签解决。
- bootstrap 使用 20261103 的上游 x86_64 根文件系统。media.py 有 minisign 验证和下载流程，归档保留了当时的校验表、签名、发行公钥和 bootstrap 压缩包。恢复 /home/builder/G15-5511/v0.3/build/bootstrap、/home/builder/G15-5511/v0.3/build/bin/apk 及 /home/builder/G15-5511/v0.3/build/inputs。原构建机在 /home/builder/G15-5511/v0.3/build/inspect 保留从已验证 APK 取出的 mount、umount、libmount 和 libblkid，供 mkram 使用。
- 固件包地址在 /home/builder/G15-5511/v0.3/release/audit/fw-urls。fetch.py 按地址表下载，验签后解到 /home/builder/G15-5511/v0.3/build/fw。运行 firmware.py 生成本机端口。kconfig.py 从通用配置生成 G15 输入，内核 Kconfig 解析后的实际配置看 /home/builder/G15-5511/v0.3/release/audit/config-6.18.66-1-g15。更新内核需一起更新微码与模块检查，并重新验证启动和回退。
- 构建源码缓存按构建树名放在 /home/builder/G15-5511/v0.3/release/sources/cports-distfiles。文件名保留 cbuild 的摘要前缀。Mesa 的附加 Rust 包按 Meson wrap 核对。Go 依赖归档对应构建树的 cbuild_cache/golang。Codex 归档包含 Cargo vendor、实际清单、锁文件与供应源配置。原始标签把工作区成员版本从 0.0.0 切到 0.177.3，配方把 rusty_v8 改成同一提交的本地路径，构建使用 --locked。Rust 工具链为 1.100.1，Go 为 1.27.3。上游 V8 库与绑定按上游哈希核对，CLI 的依赖记录没有 v8 或 deno_core，独立 code-mode-host 没随此包安装。
- build-apks.tar.zst 保留构建树里 574 个验签通过的工具和库包。按原文件名恢复到相应 cbuild APK 缓存，摘要见 /home/builder/G15-5511/v0.3/release/audit/toolchain.sha256。常规新构建还可能取用上游软件和索引。上游包的源码在 ISO 的 /sources。构建主机本身、在线服务和个人签名私钥不在交付资料中。手头缓存已验证可以断网改一个桌面包、安装和回退，未在裸机上验证完整离线重编。时间戳、密钥和个人设置也会改变镜像摘要。
