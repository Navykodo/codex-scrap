## v0.3 工作台

这张盘是给你自己用的。ISO 里的个人代理数据能被拿到文件的人读出。只把 ISO 复制到自己的 Ventoy，完整交付目录留在构建机。启动时先看桌面，点「帮助」核对平台模式和局域网状态。实体机还没跑过这一版，先试 Wi-Fi、屏幕、触控板、声音、风扇、关机和重启，确认原有数据的备份可读，再考虑安装。

硬盘只有原系统、没有准备好的空分区时，到这里就可以停。选项 1 会格式化空白 NVMe，选项 2 只接受已经建好的空 ext4 和同盘的 FAT ESP。安装器的英文提示要求按本机实际盘符确认。安装成功后若终端停在完成提示，按 Win + Shift + C 关闭该窗口，再从「电源」关机。没有修改现有 U 盘。

### 今天就能试的三件事

1. 终端输入 `scrap-manual`，按 / 搜索「风扇」，找出谁选了 balanced。按 q 退出。
2. Ctrl + 空格切换拼音。在 Firefox 输入中文，复制到终端，按 Ctrl + Shift + V 粘贴。当前会话没有剪贴板历史服务，先粘贴再关闭提供内容的窗口。顶栏、帮助、手册和 Thunar 支持中文。Firefox 的界面和安装器保留英文。
3. 拔掉网线也能写代码。手册第六章有一个用 Neovim、Clang、LLD、LLDB 和 Git 完成的小工程。联网后再试个人助手。没有预装 agy、KiCad 或数字 IC 工具链。

### 找资料

- [维修手册](/home/builder/G15-5511/v0.3/release/MANUAL.zh-CN.md)与机内 /usr/share/g15/MANUAL.zh-CN.md 相同。
- [按任务查组件](/home/builder/G15-5511/v0.3/release/COMPONENTS.zh-CN.md)列出主动选包的理由。[硬件取舍](/home/builder/G15-5511/v0.3/release/HARDWARE.zh-CN.md)说明为何保留这批驱动。
- [测试记录](/home/builder/G15-5511/v0.3/release/TESTS.zh-CN.md)区分虚拟机结论、旧真机记录和这一次仍须上机验证的项目。
- [重建方法](/home/builder/G15-5511/v0.3/release/recipes/README.zh-CN.md)解释如何改包、回退和制盘。只改软件首选项无需重建内核。
