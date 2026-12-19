# Paperang F1 Linux · 喵喵机 F1

在 Linux 上预览并打印 PDF 单页、PNG 和 JPEG，适用于已配网的喵喵机家用学习打印机 **F1**。打印数据由本机生成，经局域网直接发送到打印机。无需登录厂商账号、安装官方客户端或配置 PPD。

这是社区开发的独立 GTK 应用，与厂商无隶属关系。安装后从应用菜单启动，暂不提供 CUPS 系统打印队列。仅验证过 F1，未验证 F1S、F2 或其他机型。

## 使用前

- 打印机已经完成配网，处于开机、装纸、空闲状态。程序不负责首次配网、绑定或重置。
- 电脑与打印机在同一个可互访的局域网。电脑可以用有线网络。访客网络、客户端隔离或禁用组播可能导致发现失败。
- 仅在可信网络使用。F1 的本地接口通过 HTTP 明文传输，发现服务也不验证设备身份。请核对打印机后再发送文件，不要向公网开放端口。

## 安装

下载源代码并解压，在含有本 README 的目录打开终端。使用普通用户执行，路径可以含空格。安装器采用系统的 /usr/bin/python3。

**Ubuntu 或 Debian 系发行版**，如果尚未安装依赖，可执行：

```sh
sh install.sh --deps
```

只有安装系统依赖时调用 sudo apt-get。已经备齐依赖或使用其他发行版时运行：

```sh
sh install.sh
```

需要 Python 3.10+、Pillow 9.1+、PyGObject、GTK 4.6+、dbus-python、Avahi、Poppler 的 pdftoppm 和 DejaVu Sans。蓝牙信息功能另需 BlueZ 的 bluetoothctl。自动发现需运行 avahi-daemon。系统依赖名称因发行版而异。

安装完成后，在应用菜单搜索 **喵喵机 F1 Linux** 或运行：

```sh
~/.local/bin/paperang-f1
```

也可以不安装，备齐依赖后在源码目录执行 `/usr/bin/python3 f1.py`。应用安装在 `~/.local/share/paperang-f1-linux/`，安装后可以移动源码。更新时从新版本目录重新运行安装脚本。

## 第一次打印

1. 等待约 3 秒。仅发现一台 F1 时会自动选中，多台设备时请按名称和地址选择。
2. 点击「测试条」查看预览，确认后点击「打印当前预览」。这会实际消耗热敏纸。
3. 点击「选择文件」打开图片或 PDF。PDF 可用页码切换。每次仅提交当前预览的一页。Word 文档请先在 LibreOffice 或 WPS 中导出为 PDF。
4. 等待任务完成提示。程序会检查设备型号和空闲状态，并核对任务编号。若连接中断，请先查看是否已出纸，再决定是否重印。

横向页面自动旋转，图像按比例缩放到 A4 页面并保留页边距。预览用于检查方向和布局，热敏纸上的黑白效果可能与预览不同。

## 发现与诊断

以下示例在源码目录执行。安装后可将 `/usr/bin/python3 f1.py` 换成 `~/.local/bin/paperang-f1`。

```sh
/usr/bin/python3 f1.py --list
/usr/bin/python3 f1.py --status
/usr/bin/python3 f1.py --bluetooth
```

- **发现不到打印机**：检查 `systemctl is-active avahi-daemon`，等待网络恢复后点击「重新搜索」。自动发现通过 Avahi 浏览 IPv4 的 `_paperang._tcp.local`，仅列出名称匹配 F1 且端口为 631 的记录。
- **组播不可用**：从路由器的设备列表确认打印机 IPv4 地址，关闭已运行的应用，再执行以下命令。地址只用于本次运行。
  ```sh
  read -r -p 'F1 IPv4 地址: ' ip
  /usr/bin/python3 f1.py --host "$ip" --status
  /usr/bin/python3 f1.py --host "$ip"
  ```
- **蓝牙信息**：先在系统蓝牙设置里搜索 F1。程序从 BlueZ 已发现的设备中匹配名称，只有唯一匹配时才连接。可使用 `--bluetooth MAC地址` 指定目标。蓝牙只读型号和固件，打印仍走局域网。
- **任务超时**：不要连续点击打印。先检查打印机指示灯、纸仓与网络，再查询状态。程序不会自动重发文档。

## 卸载

```sh
sh ~/.local/share/paperang-f1-linux/uninstall.sh
```

仅移除本程序的安装文件、命令和菜单入口，保留系统依赖与个人文档。

## 开发与测试

| 文件 | 用途 |
| --- | --- |
| f1.py | GTK 界面与命令行入口 |
| discovery.py | Avahi 发现、手动地址与 BlueZ 设备匹配 |
| raster.py | PDF 和图片栅格化、霍夫曼压缩、分帧与 CRC 校验 |
| printer.py | F1 的 IPP 请求、任务状态轮询与蓝牙查询 |

在源码目录运行离线测试，无需连接打印机，也不会出纸：

```sh
/usr/bin/python3 -B -m unittest discover -s tests -v
```

开发环境为 Ubuntu 26.04 ARM64。原型已在 F1 上完成实际打印，整理版已验证局域网发现和设备状态查询。其他 CPU 架构和发行版尚待实机验证。

提交问题时请提供发行版、CPU 架构、固件版本、复现步骤及已脱敏的错误信息。请遮盖设备名后缀、IP、蓝牙地址、序列号和私人文档内容。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。
