# SCRAP 随盘源码

先在可写目录中解开 scrap.tar，查看其中的 SCRAP.md 和 src/REBUILD.zh-CN.md。原版补发另有 README.md。查看软件包无需安装系统，也无需联网。

- audit/packages.tsv 将包名对应到版本和源包。按源包在 audit/source-index.tsv 中找到配方。audit/bootstrap.tsv 单列 Live 引导环境。
- audit/inputs.tsv 的 owners、bundle、path 和 sha256 分别给出使用者、分包、包内路径和文件摘要。一个原料可以由多个包共用。未使用外部原料的包直接看配方旁的文件。
- 例如将光盘挂到 /mnt/scrap 后，在自己的空目录中运行下面的命令，即可找到合成器源码。第一次校验需要读完整个源码目录。

```sh
(cd /mnt/scrap/sources && sha256sum -c SHA256SUMS)
tar -xf /mnt/scrap/sources/scrap.tar
tar -xf /mnt/scrap/sources/base.tar dwl
```

查看其他包时替换分包和包内路径。源码目录独立于安装数据，启动不会把它装进内存，也不会自动写入 SSD。固件清单、二进制构建输入和个人数据的边界见源码树里的说明。原料保留上游许可，签名私钥和配对信息请单独保管。
