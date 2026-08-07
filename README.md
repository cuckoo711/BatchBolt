# BatchBolt

<p align="center">
  <img src="logo_boot_220.png" width="120" alt="BatchBolt Logo">
</p>

<p align="center">
  <strong>高性能多线程递归文件复制工具</strong><br>
  专为大量小文件场景设计，128 线程并发，秒杀海量文件
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-blue?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/python-3.10+-yellow?style=flat-square&logo=python" alt="python">
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="license">
  <img src="https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square&logo=windows" alt="platform">
</p>

---

## 为什么需要 BatchBolt？

Windows 自带的文件复制在面对**数万个小文件**时极其低效 —— 单线程逐文件 I/O，吞吐量低到令人崩溃。

BatchBolt 通过 **多线程并发 I/O** 彻底解决这个问题：

| 场景 | 文件数 | 总大小 | 耗时 | 吞吐 |
|------|--------|--------|------|------|
| 小文件批量复制 | 27,008 | 5.22 GB | **102 秒** | 53 MB/s / 264 文件/秒 |

## 功能特性

- **128 线程并发** — 可调 1~2048 线程，充分利用多核 + SSD 随机 I/O
- **递归目录复制** — 自动遍历所有子目录，保持原始目录结构
- **双版本** — CLI 命令行版 + Qt GUI 桌面版（深色主题）
- **实时进度** — 进度条、速度、ETA、失败计数
- **预演模式** — 只扫描不复制，预估工作量
- **优雅停止** — 随时中断，已提交任务安全完成
- **即开即用** — 单文件 exe，无需 Python 环境

## 快速开始

### 使用 exe（推荐）

从 [Releases](https://github.com/cuckoo711/BatchBolt/releases) 下载：

| 文件 | 说明 |
|------|------|
| `BatchBolt-v2.0.0-win64-cli.zip` | 命令行版，适合脚本自动化 |
| `BatchBolt-v2.0.0-win64-gui.zip` | 桌面版，双击即用 |

### 使用 Python 源码

```bash
# 安装依赖
pip install PySide6

# CLI 版
python fast_copy.py <源目录> <目标目录> -t 128

# GUI 版
python fast_copy_gui.py
```

## CLI 用法

```bash
# 递归复制
python fast_copy.py G:\data X:\backup

# 256 线程
python fast_copy.py G:\data X:\backup -t 256

# 预演模式（只扫描不复制）
python fast_copy.py G:\data X:\backup --dry

# 查看目录树
python fast_copy.py --list G:\data
```

```
FastBatchCopy v1.0.0 - 高性能多线程递归文件复制工具

positional arguments:
  src                   源目录路径
  dst                   目标目录路径

options:
  -t, --threads THREADS 并发线程数 (默认 128)
  --dry                 预演模式：扫描并显示统计信息，但不实际复制
  --list DIR            仅列出指定目录的递归树结构
```

## GUI 界面

<p align="center">
  <img src="https://img.shields.io/badge/GUI-PySide6_·_深色主题-00BCD4?style=for-the-badge" alt="GUI">
</p>

- 目录浏览选择
- 线程数可调 (1~2048)
- 预演模式复选框
- 进度条 + 实时统计
- 滚动日志面板
- 优雅停止按钮

## 从源码构建

```bash
pip install PyInstaller PySide6 Pillow

# CLI 版
py -m PyInstaller --onefile --console --name BatchBolt fast_copy.py

# GUI 版
py -m PyInstaller --onefile --noconsole --name BatchBoltGUI \
  --icon icon.ico \
  --add-data "logo_boot_220.png;." \
  --add-data "icon.ico;." \
  fast_copy_gui.py
```

## 项目结构

```
BatchBolt/
├── fast_copy.py          # CLI 版源码
├── fast_copy_gui.py      # GUI 版源码 (PySide6)
├── logo_boot_220.png     # 项目 Logo
├── icon.ico              # exe 图标
└── README.md
```

## 技术栈

- **Python 3.10+**
- **concurrent.futures.ThreadPoolExecutor** — 线程池并发
- **PySide6 (Qt6)** — GUI 框架
- **PyInstaller** — exe 打包

## 许可

MIT License

---

<p align="center">
  不咕鸟 · <a href="https://github.com/cuckoo711">github.com/cuckoo711</a>
</p>
