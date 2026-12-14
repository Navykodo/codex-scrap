# 下一版的制盘入口

从 [0.3 的可编辑快照](../0.3/) 复制一份独立工作树，再用[这里的脚本](src/)覆盖同名文件并加入新文件。原版源码、各次硬盘更新和制盘流程分开维护。更新包的版本需同步到选包逻辑，不能直接把三个更新目录叠到旧软件包上。

## 发行前检查

1. 以签名 APK 实际解析结果为准。先执行原构建准备，确认使用自己的本机配置、签名及构建沙盒。原版的公开源码已将用户名替换为 builder，将配对网络替换为文档示例。构建前自行配置实际信任关系。
2. [build-image](src/build-image) 先生成内存盘和内核，记录安装事务，归档构建输入并按包定位配方。发版流程使用 [publish-local](src/publish-local)，它还负责更新本地设置包并建立测试环境。
3. [collect.py](src/sourcekit/collect.py) 对照 APK 的 repo-commit 还原完整配方目录，单独检查 Live 系统与 EFI GRUB。只从白名单复制源码和清单。Git 发布前再检查个人数据。
4. [inputs.tsv](src/sourcekit/inputs.tsv) 按 SHA-256 去重。每行列出一个文件、使用者、归档路径、来源、分包及类别。archive 表示从本地已核对的构建归档获取。[pins.tsv](src/sourcekit/pins.tsv) 记录各配方摘要和排序后的全部原料摘要。无外部输入使用短横线。两个特殊项记录 cports 基线提交和 EFI GRUB 构建版本。改包时检查对应版本、源码、附带文件、生成器和依赖并更新两份表。来源不明的材料不能仅凭下载成功就写进锁定清单。
5. [mkiso](src/mkiso) 先生成独立的 /sources，再制作 ISO。每个 tar 保留上游原件和许可证。[校验程序](src/sourcekit/check.py) 对照锁定清单逐个检查原料，从最终 ISO 逐个读回所有分包。[seal](src/seal) 再次核对源码树和 ISO 后生成交付摘要。虚拟 USB 的 NTFS 分区只在临时文件中生成，使用 ntfs-3g 的工具，无需挂载真实磁盘。

## 离线复用

例如先将上版镜像挂载在 /mnt/scrap，构建主目录采用 /home/builder/G15-5511/v0.3。构建工具使用 Python 3.12、Git、curl、tar 和原版重建文档所列的工具。

```sh
export SCRAP_SOURCE_MEDIA=/mnt/scrap/sources
export SCRAP_SOURCE_CACHE=/home/builder/scrap-source-cache
python3 -B /home/builder/G15-5511/v0.3/src/sourcekit/fetch.py "$SCRAP_SOURCE_CACHE" --media "$SCRAP_SOURCE_MEDIA"
```

缓存仅接受与当前锁定摘要一致的文件。上版没有的新文件需要从对应上游或本地构建归档补齐。源码归档没有包含搭建整个编译环境所需的全部工具二进制。不要把归档校验成功等同于完整系统已断网编译通过。

当前脚本沿用 0.3 的目标名和软件包版本。实际发布下一版之前，要更新版本、锁定清单、硬件选择及测试记录。避免在原版交付目录上直接制盘。
