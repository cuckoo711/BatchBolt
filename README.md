# BatchBolt

高性能多线程递归文件复制工具，专为大量小文件场景设计。

## 特性

- **128 线程并发** — 大幅提升小文件 I/O 吞吐
- **递归目录复制** — 自动保持原始目录结构
- **实时进度反馈** — 进度条、速度、ETA 一目了然
- **双版本** — CLI 命令行版 + Qt GUI 桌面版
- **即开即用** — 单文件 exe，无需 Python 环境

## 使用

### CLI 版

```bash
# 递归复制
python fast_copy.py <源目录> <目标目录>

# 指定线程数
python fast_copy.py <源目录> <目标目录> -t 256

# 预演模式（只扫描不复制）
python fast_copy.py <源目录> <目标目录> --dry

# 查看目录树
python fast_copy.py --list <目录>
```

### GUI 版

```bash
python fast_copy_gui.py
```

双击启动，选择源目录和目标目录，点击"开始复制"即可。

## 打包为 exe

```bash
pip install PyInstaller PySide6 Pillow

# CLI 版
py -m PyInstaller --onefile --console --name BatchBolt fast_copy.py

# GUI 版
py -m PyInstaller --onefile --noconsole --name BatchBoltGUI \
  --icon icon.ico --add-data "logo_boot_220.png;." --add-data "icon.ico;." \
  fast_copy_gui.py
```

## 性能参考

| 场景 | 文件数 | 大小 | 耗时 | 速度 |
|------|--------|------|------|------|
| 小文件批量复制 | 27,008 | 5.22 GB | 102s | 53 MB/s |

## 署名

不咕鸟 · [github.com/cuckoo711](https://github.com/cuckoo711)
