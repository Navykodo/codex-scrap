# SCRAP Core 1 · 第一台机床

先学会改造 SCRAP 自己。开机只进本地终端，手动运行 `box` 才启用开发工具。移走整个 `/opt/blackbox`，本体仍可登录、编辑、比较、保存文件和关机。

这是给已安装 SCRAP 0.3 的 Dell G15 5511 做的**并行试用版**。通过 Git 交付，沿用原机的分区、GRUB 和账户。无需 SSH、U 盘、重新分区或重新设置密码。默认仍启动 0.3。首次安装额外需要至少 4 GiB 可用空间。暂时保留两套用户态，整盘占用会增加。

**给戴尔上 Codex 的一句话**

> 接手 SCRAP Core 1。按仓库内的交接说明和首装流程检查、安装并验证，保留 0.3 默认启动。遇到不匹配先查原因。停在手动重启前。

## 在 0.3 上安装

用 `scrap` 账号打开终端。下面假定仓库放在两个环境都能读写的 `/home/scrap/src`。首次获取只需 GitHub 网络，之后组装和安装可离线完成。

```sh
mkdir -p /home/scrap/src
git clone --depth 1 https://github.com/Navykodo/codex-scrap.git /home/scrap/src/codex-scrap
```

已有这份工作树就保留它。先用 `git -C /home/scrap/src/codex-scrap status --short --branch` 查看本地改动，干净且仍在跟踪原分支时用 `git -C /home/scrap/src/codex-scrap pull --ff-only`。不要为了更新丢弃自己写的代码。原来放在 `/home/scrap/codex-scrap` 的仓库也可以继续用，替换下面的路径即可，但 tty1 默认只共享源码和输出这两个目录。

```sh
doas /home/scrap/src/codex-scrap/scrap/core1/scrap-deploy check &&
doas /home/scrap/src/codex-scrap/scrap/core1/scrap-deploy install &&
doas /home/scrap/src/codex-scrap/scrap/core1/scrap-deploy verify
```

- `check` 校验机型、UEFI、NVMe、ext4、账户、版本、可用空间和 GRUB 入口。临时提取已签名 APK，在内存中组装本体，不发布任何文件。
- `install` 首次在本机复制工具根，写入独立的内核和内存盘，最后原子写入 `/boot/grub/custom.cfg`。遇到别人的自定义菜单就停止。不会执行 `update-grub`，不会写 EFI 分区或自动重启。
- `verify` 回读启动文件、检查工具入口和 Codex 配套二进制，报告来源数。确认命令成功后保存当前工作，再手动重启。
- 需要原版 `6.18.66-1-g15` 内核和 Codex CLI `0.177.3`。若只缺执行助手，先在 0.3 用普通用户运行 `sh /home/scrap/src/codex-scrap/install.sh` 安装仓库已有的热修，再预检。其他摘要不一致时先查对应 APK 和本机变更。不要绕过校验。

GitHub 不通时，也可以把交付的 Git bundle 放到戴尔 `/home/scrap/SCRAP-Core-1.bundle`，用 `git clone -b main /home/scrap/SCRAP-Core-1.bundle /home/scrap/src/codex-scrap` 代替联网克隆。首次安装无需从网上下载另一个镜像。

## 第一次开机

1. 在 GRUB 菜单手选 **SCRAP Core 1**。不选择就照常进入 0.3。用原来的 `scrap` 和密码登录。密码输入时不回显。
2. 在 tty1 运行 `core-info`。看见 19 个本体来源和用户运行目录后，用 `vi /home/scrap/src/first.txt` 写一行，保存。检查电源模式。显示 `unknown` 时请先查 `/var/log/profile.log`。本体只尝试设为 `balanced`，风扇曲线仍由固件管理。
3. 运行 `box`，按提示输入管理密码。自动切到 tty2 后用原账户再登录。运行 `/opt/scrap/check-codex`，看到 `passed` 后再连网。该命令用本地模拟响应驱动真实 Codex、执行助手和写入沙盒，在临时目录里复制并回读随机内容。无需密钥，不访问模型服务。
4. 在 tty2 运行 `iwctl station list` 查看无线网卡。原有 iwd 配置在首次安装时已复制。需要时通过 `iwctl` 连接，检查 `ip route`、`getent hosts github.com` 和 `curl -I https://github.com`。再进入 `/home/scrap/src/codex-scrap` 启动 `codex` 或沿用 `g15-codex`。中文输入和图形程序用 `g15-desktop`，显示异常时试 `g15-desktop --software`。
5. 回到 tty1 用 **Ctrl+Alt+F1**。切回已有工作会话用 **Ctrl+Alt+F2**。保存好工作再运行 `box stop`，它会终止整个工具会话。用 tty1 的 `poweroff` 或 `reboot` 关机或重启。首版不要依赖桌面的锁屏、电源菜单或工具环境里的 `doas`。

**第一次要保住的退路**是原来的 0.3。黑盒出错时回到 tty1，运行 `box status`、`doas tail -60 /var/log/box.log`。在能关机时正常关机，下一次选 0.3。如果 Core 的登录、显示或键盘有问题，重新开机直接选旧项即可。暂时不要卸载旧系统、替换默认项、删除旧内核或改变独显直连设置。

## 如何继续删改

| 想做的事 | 入口 |
| --- | --- |
| 改登录时看到的文字 | `/home/scrap/src/codex-scrap/scrap/core1/system/etc/issue` |
| 看内核之后首先运行什么 | `/home/scrap/src/codex-scrap/scrap/core1/system/init` |
| 查启动、挂载和登录 | `/home/scrap/src/codex-scrap/scrap/core1/system/usr/libexec/core-start` |
| 查平衡模式 | `/home/scrap/src/codex-scrap/scrap/core1/system/usr/bin/g15-balance` |
| 删一个工具或追一个库的来源 | `/home/scrap/src/codex-scrap/scrap/core1/inputs.tsv` 和 `/home/scrap/src/codex-scrap/scrap/core1/build.py` |
| 改工作环境 | `/home/scrap/src/codex-scrap/scrap/core1/box/dinit.d/boot` |
| 查验证记录、依赖边界和重建方法 | [维护说明](MAINTAIN.md) |
| 给下一次 Codex 会话 | [交接说明](AGENTS.md) |

最小练习是改一行欢迎文字，再在 0.3 运行 `install` 和 `verify`。同内容复用同一启动目录。工具目录的改动要用 `refresh-box` 才会复制到新工具版本。工作环境里的编辑会写回共享工作树，发布启动项统一从 0.3 进行。

## 撤回

回到 0.3 后按目标选择一条。不要顺序执行。

| 目标 | 命令 |
| --- | --- |
| 取消整个新启动项 | `doas /home/scrap/src/codex-scrap/scrap/core1/scrap-deploy rollback` |
| 切回上次的本体构建，需有两个不同版本 | `doas /home/scrap/src/codex-scrap/scrap/core1/scrap-deploy previous` |
| 从 0.3 制作并切换到新的工具副本 | `doas /home/scrap/src/codex-scrap/scrap/core1/scrap-deploy refresh-box` |
| 切回旧工具版本，把最后一个参数换成安装时打印的名称 | `doas /home/scrap/src/codex-scrap/scrap/core1/scrap-deploy select-box box-0123456789` |

`rollback` 只移除内容完全匹配的新版菜单。用户文件、工具数据和版本目录都保留。重新运行 `install` 可以恢复入口。切换版本不会回滚用户数据，改动数据格式前单独备份。
