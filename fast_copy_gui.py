"""
FastBatchCopy GUI - 高性能多线程递归文件复制工具 (Qt GUI 版)
作者: 不咕鸟 (cuckoo711)
GitHub: https://github.com/cuckoo711
"""

import os
import sys
import shutil
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QSpinBox, QCheckBox,
    QProgressBar, QPlainTextEdit, QFileDialog, QFrame,
    QSizePolicy, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, QThread, Signal, Slot, QTimer, QUrl
from PySide6.QtGui import QFont, QColor, QDesktopServices, QIcon, QPalette, QPixmap

VERSION = "2.0.0"

# Logo 资源路径（打包后由 PyInstaller --add-data 解压到临时目录）
if getattr(sys, 'frozen', False):
    _BASE_DIR = sys._MEIPASS
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))

LOGO_PATH = os.path.join(_BASE_DIR, "logo_boot_220.png")
ICON_PATH = os.path.join(_BASE_DIR, "icon.ico")
DEFAULT_THREADS = 128
MAX_LOG_LINES = 5000

# ─── 深色主题样式 ──────────────────────────────────────────────

DARK_STYLE = """
QMainWindow {
    background-color: #1e1e2e;
}
QWidget {
    color: #e0e0e0;
    font-family: "Segoe UI", "Microsoft YaHei UI", sans-serif;
    font-size: 13px;
}
QLabel {
    color: #c0c0d0;
    background: transparent;
}
QLabel#titleLabel {
    font-size: 22px;
    font-weight: bold;
    color: #ffffff;
}
QLabel#versionLabel {
    font-size: 11px;
    color: #666680;
}
QLabel#footerLabel {
    font-size: 11px;
    color: #8888a0;
}
QLabel#statsLabel {
    font-size: 12px;
    color: #a0a0b8;
}
QLineEdit {
    background-color: #2e2e42;
    border: 1px solid #4a4a5e;
    border-radius: 6px;
    padding: 7px 12px;
    color: #e0e0e0;
    selection-background-color: #00BCD4;
}
QLineEdit:focus {
    border: 1px solid #00BCD4;
}
QLineEdit:read-only {
    background-color: #252538;
    color: #8888a0;
}
QPushButton {
    background-color: #363649;
    border: 1px solid #4a4a5e;
    border-radius: 6px;
    padding: 8px 20px;
    color: #e0e0e0;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #40405a;
    border: 1px solid #5a5a70;
}
QPushButton:pressed {
    background-color: #2a2a3c;
}
QPushButton#startBtn {
    background-color: #00838F;
    border: 1px solid #00BCD4;
    color: #ffffff;
    font-weight: bold;
    padding: 10px 36px;
    font-size: 14px;
}
QPushButton#startBtn:hover {
    background-color: #00ACC1;
}
QPushButton#startBtn:pressed {
    background-color: #006064;
}
QPushButton#startBtn:disabled {
    background-color: #2a3a3c;
    color: #607070;
    border: 1px solid #3a4a4c;
}
QPushButton#stopBtn {
    background-color: #5c2028;
    border: 1px solid #c62828;
    color: #ff8a80;
    font-weight: bold;
    padding: 10px 24px;
    font-size: 14px;
}
QPushButton#stopBtn:hover {
    background-color: #7f2c36;
}
QPushButton#stopBtn:disabled {
    background-color: #3a2028;
    color: #604040;
    border: 1px solid #4a2828;
}
QPushButton#browseBtn {
    padding: 7px 14px;
    min-width: 60px;
}
QSpinBox {
    background-color: #2e2e42;
    border: 1px solid #4a4a5e;
    border-radius: 6px;
    padding: 6px 10px;
    color: #e0e0e0;
}
QSpinBox:focus {
    border: 1px solid #00BCD4;
}
QSpinBox::up-button, QSpinBox::down-button {
    background-color: #3a3a50;
    border: none;
    width: 20px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background-color: #4a4a60;
}
QCheckBox {
    spacing: 8px;
    color: #c0c0d0;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid #4a4a5e;
    background-color: #2e2e42;
}
QCheckBox::indicator:checked {
    background-color: #00838F;
    border: 1px solid #00BCD4;
}
QProgressBar {
    background-color: #2a2a3c;
    border: 1px solid #3a3a4e;
    border-radius: 8px;
    height: 28px;
    text-align: center;
    font-weight: bold;
    font-size: 12px;
    color: #ffffff;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #006064, stop:0.5 #00BCD4, stop:1 #26C6DA);
    border-radius: 7px;
}
QPlainTextEdit#logPanel {
    background-color: #16161e;
    border: 1px solid #3a3a4e;
    border-radius: 8px;
    padding: 8px;
    font-family: "Cascadia Code", "Consolas", "Source Code Pro", monospace;
    font-size: 12px;
    color: #b0b0c8;
    selection-background-color: #006064;
}
QFrame#card {
    background-color: #2a2a3c;
    border: 1px solid #3a3a4e;
    border-radius: 10px;
    padding: 16px;
}
QFrame#separator {
    background-color: #3a3a4e;
    max-height: 1px;
}
"""

# ─── 工具函数 ──────────────────────────────────────────────────

def human_size(nbytes: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def collect_files(src: str, dst: str):
    tasks = []
    dir_count = 0
    for root, dirs, files in os.walk(src):
        dir_count += 1
        rel = os.path.relpath(root, src)
        dst_dir = os.path.join(dst, rel) if rel != "." else dst
        for f in files:
            tasks.append((os.path.join(root, f), os.path.join(dst_dir, f)))
    return tasks, dir_count


def copy_one(src_path: str, dst_path: str) -> tuple:
    try:
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        size = os.path.getsize(src_path)
        shutil.copy2(src_path, dst_path)
        return (os.path.basename(src_path), True, "", size)
    except Exception as e:
        return (os.path.basename(src_path), False, str(e), 0)


# ─── 后台工作线程 ──────────────────────────────────────────────

class CopyWorker(QThread):
    signal_log = Signal(str)
    signal_scan_done = Signal(int, int, int, dict, dict)  # total, dir_count, total_size, dir_files, dir_sizes
    signal_progress = Signal(int, int, int, float, int, float)  # done, total, bytes, speed, fails, eta
    signal_finished = Signal(int, int, float, int)  # success, fail, elapsed, dir_count
    signal_error = Signal(str, str)

    def __init__(self, src: str, dst: str, threads: int, dry_run: bool = False):
        super().__init__()
        self.src = src
        self.dst = dst
        self.threads = threads
        self.dry_run = dry_run
        self._stop_event = threading.Event()

    def request_stop(self):
        self._stop_event.set()

    def run(self):
        self.signal_log.emit(f"源目录: {self.src}")
        self.signal_log.emit(f"目标目录: {self.dst}")
        self.signal_log.emit(f"线程数: {self.threads}")
        if self.dry_run:
            self.signal_log.emit("[预演模式] 不执行实际复制")
        self.signal_log.emit("")

        # 扫描阶段
        self.signal_log.emit("正在递归扫描目录结构...")
        t0 = time.time()
        try:
            tasks, dir_count = collect_files(self.src, self.dst)
        except Exception as e:
            self.signal_log.emit(f"扫描失败: {e}")
            self.signal_finished.emit(0, 0, 0.0, 0)
            return

        total = len(tasks)
        t_scan = time.time() - t0

        if total == 0:
            self.signal_log.emit("源目录下没有找到任何文件。")
            self.signal_finished.emit(0, 0, 0.0, 0)
            return

        total_size = sum(os.path.getsize(s) for s, _ in tasks)
        self.signal_log.emit(f"扫描完成 (耗时 {t_scan:.1f}s):")
        self.signal_log.emit(f"  子目录数: {dir_count}")
        self.signal_log.emit(f"  文件总数: {total:,}")
        self.signal_log.emit(f"  数据总量: {human_size(total_size)}")
        self.signal_log.emit("")

        # 子目录分布
        dir_file_map: dict[str, int] = {}
        dir_size_map: dict[str, int] = {}
        for s, _ in tasks:
            rel = os.path.relpath(os.path.dirname(s), self.src)
            dir_file_map[rel] = dir_file_map.get(rel, 0) + 1
            dir_size_map[rel] = dir_size_map.get(rel, 0) + os.path.getsize(s)

        self.signal_log.emit("子目录分布:")
        for rel in sorted(dir_file_map.keys()):
            label = rel if rel != "." else "(根目录)"
            self.signal_log.emit(f"  {label}: {dir_file_map[rel]:,} 文件, {human_size(dir_size_map[rel])}")
        self.signal_log.emit("")

        self.signal_scan_done.emit(total, dir_count, total_size, dir_file_map, dir_size_map)

        if self.dry_run:
            self.signal_log.emit("[预演模式] 扫描完成，不执行实际复制。")
            self.signal_finished.emit(0, 0, 0.0, dir_count)
            return

        # 复制阶段
        self.signal_log.emit(f"开始复制 (使用 {self.threads} 个线程)...")
        self.signal_log.emit("")

        done_count = 0
        fail_count = 0
        copied_bytes = 0
        t_start = time.time()
        last_report = t_start

        with ThreadPoolExecutor(max_workers=self.threads) as pool:
            futures = {
                pool.submit(copy_one, s, d): (s, d) for s, d in tasks
            }

            for future in as_completed(futures):
                if self._stop_event.is_set():
                    # 等待已提交的任务完成，但不再处理
                    self.signal_log.emit("")
                    self.signal_log.emit("用户请求停止，正在等待已提交任务完成...")
                    break

                name, ok, err, fsize = future.result()
                done_count += 1
                if ok:
                    copied_bytes += fsize
                else:
                    fail_count += 1
                    self.signal_error.emit(name, err)

                now = time.time()
                if now - last_report >= 0.5 or done_count == total:
                    elapsed = now - t_start
                    speed = copied_bytes / (1024**2) / elapsed if elapsed > 0 else 0
                    eta = (elapsed / done_count * (total - done_count)) if done_count > 0 else 0
                    self.signal_progress.emit(done_count, total, copied_bytes, speed, fail_count, eta)

                    if now - last_report >= 3.0:
                        pct = done_count / total * 100
                        self.signal_log.emit(
                            f"  进度 {pct:.1f}% │ {done_count:,}/{total:,} │ "
                            f"{human_size(copied_bytes)} │ {speed:.1f} MB/s │ "
                            f"失败:{fail_count} │ ETA:{eta:.0f}s"
                        )
                        last_report = now

        elapsed_total = time.time() - t_start
        success = done_count - fail_count

        self.signal_log.emit("")
        if self._stop_event.is_set():
            self.signal_log.emit(f"=== 复制已停止 ===")
        else:
            self.signal_log.emit(f"=== 复制完成 ===")
        self.signal_log.emit(f"  子目录数: {dir_count}")
        self.signal_log.emit(f"  文件总数: {total:,}")
        self.signal_log.emit(f"  成功:     {success:,}")
        self.signal_log.emit(f"  失败:     {fail_count:,}")
        self.signal_log.emit(f"  数据总量: {human_size(total_size)}")
        self.signal_log.emit(f"  总耗时:   {elapsed_total:.1f}s")
        if elapsed_total > 0:
            self.signal_log.emit(f"  平均速度: {human_size(int(total_size / elapsed_total))}/s")
            self.signal_log.emit(f"  文件吞吐: {total / elapsed_total:.0f} 文件/秒")

        self.signal_finished.emit(success, fail_count, elapsed_total, dir_count)


# ─── 主窗口 ────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self._build_ui()
        self._apply_style()

    def _apply_style(self):
        self.setStyleSheet(DARK_STYLE)

    def _build_ui(self):
        self.setWindowTitle(f"FastBatchCopy v{VERSION}")
        self.setMinimumSize(720, 620)
        self.resize(780, 680)

        # 设置窗口图标
        if os.path.exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))
        elif os.path.exists(LOGO_PATH):
            self.setWindowIcon(QIcon(LOGO_PATH))

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(24, 20, 24, 16)
        root_layout.setSpacing(14)

        # ── 标题栏 ──
        title_row = QHBoxLayout()
        title_row.setSpacing(10)

        # Logo 图片
        logo_label = QLabel()
        logo_label.setStyleSheet("background: transparent;")
        if os.path.exists(LOGO_PATH):
            pixmap = QPixmap(LOGO_PATH).scaled(
                36, 36, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            logo_label.setPixmap(pixmap)
        title_row.addWidget(logo_label)

        title_label = QLabel("FastBatchCopy")
        title_label.setObjectName("titleLabel")
        title_row.addWidget(title_label)

        ver_label = QLabel(f"v{VERSION}")
        ver_label.setObjectName("versionLabel")
        title_row.addWidget(ver_label)
        title_row.addStretch()

        author_label = QLabel()
        author_label.setObjectName("footerLabel")
        author_label.setText(
            '<span style="color:#8888a0;">不咕鸟 · </span>'
            '<a href="https://github.com/cuckoo711" style="color:#00BCD4; text-decoration:none;">'
            'github.com/cuckoo711</a>'
        )
        author_label.setOpenExternalLinks(True)
        title_row.addWidget(author_label)
        root_layout.addLayout(title_row)

        sep = QFrame()
        sep.setObjectName("separator")
        sep.setFrameShape(QFrame.Shape.HLine)
        root_layout.addWidget(sep)

        # ── 目录选择卡片 ──
        path_card = QFrame()
        path_card.setObjectName("card")
        path_layout = QVBoxLayout(path_card)
        path_layout.setSpacing(10)

        # 源目录
        src_row = QHBoxLayout()
        src_row.setSpacing(8)
        src_label = QLabel("源目录")
        src_label.setFixedWidth(56)
        src_row.addWidget(src_label)
        self.src_edit = QLineEdit()
        self.src_edit.setPlaceholderText("选择要复制的源目录...")
        src_row.addWidget(self.src_edit, 1)
        self.src_browse = QPushButton("浏览...")
        self.src_browse.setObjectName("browseBtn")
        self.src_browse.clicked.connect(lambda: self._browse_dir(self.src_edit))
        src_row.addWidget(self.src_browse)
        path_layout.addLayout(src_row)

        # 目标目录
        dst_row = QHBoxLayout()
        dst_row.setSpacing(8)
        dst_label = QLabel("目标目录")
        dst_label.setFixedWidth(56)
        dst_row.addWidget(dst_label)
        self.dst_edit = QLineEdit()
        self.dst_edit.setPlaceholderText("选择目标目录...")
        dst_row.addWidget(self.dst_edit, 1)
        self.dst_browse = QPushButton("浏览...")
        self.dst_browse.setObjectName("browseBtn")
        self.dst_browse.clicked.connect(lambda: self._browse_dir(self.dst_edit))
        dst_row.addWidget(self.dst_browse)
        path_layout.addLayout(dst_row)

        root_layout.addWidget(path_card)

        # ── 选项行 ──
        opt_row = QHBoxLayout()
        opt_row.setSpacing(16)

        threads_label = QLabel("线程数")
        opt_row.addWidget(threads_label)
        self.threads_spin = QSpinBox()
        self.threads_spin.setRange(1, 2048)
        self.threads_spin.setValue(DEFAULT_THREADS)
        self.threads_spin.setFixedWidth(100)
        opt_row.addWidget(self.threads_spin)

        opt_row.addSpacing(20)

        self.dry_check = QCheckBox("预演模式（不实际复制）")
        opt_row.addWidget(self.dry_check)

        opt_row.addStretch()
        root_layout.addLayout(opt_row)

        # ── 操作按钮 ──
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.start_btn = QPushButton("开始复制")
        self.start_btn.setObjectName("startBtn")
        self.start_btn.clicked.connect(self._on_start)
        btn_row.addWidget(self.start_btn)

        self.stop_btn = QPushButton("停止")
        self.stop_btn.setObjectName("stopBtn")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._on_stop)
        btn_row.addWidget(self.stop_btn)

        btn_row.addStretch()

        self.clear_btn = QPushButton("清空日志")
        self.clear_btn.clicked.connect(lambda: self.log_panel.clear())
        btn_row.addWidget(self.clear_btn)

        root_layout.addLayout(btn_row)

        # ── 进度区 ──
        progress_card = QFrame()
        progress_card.setObjectName("card")
        progress_layout = QVBoxLayout(progress_card)
        progress_layout.setSpacing(8)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("就绪")
        progress_layout.addWidget(self.progress_bar)

        self.stats_label = QLabel("等待开始...")
        self.stats_label.setObjectName("statsLabel")
        progress_layout.addWidget(self.stats_label)

        root_layout.addWidget(progress_card)

        # ── 日志面板 ──
        log_label = QLabel("运行日志")
        log_label.setStyleSheet("color: #8888a0; font-size: 11px; margin-top: 4px;")
        root_layout.addWidget(log_label)

        self.log_panel = QPlainTextEdit()
        self.log_panel.setObjectName("logPanel")
        self.log_panel.setReadOnly(True)
        self.log_panel.setMaximumBlockCount(MAX_LOG_LINES)
        self.log_panel.setMinimumHeight(180)
        self.log_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        root_layout.addWidget(self.log_panel, 1)

        # ── 底部署名 ──
        footer = QLabel()
        footer.setObjectName("footerLabel")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setText(
            '<span style="color:#555568;">FastBatchCopy · 高性能多线程递归文件复制工具 · </span>'
            '<a href="https://github.com/cuckoo711" style="color:#00838F; text-decoration:none;">'
            '不咕鸟 @cuckoo711</a>'
        )
        footer.setOpenExternalLinks(True)
        root_layout.addWidget(footer)

        # 初始日志
        self._append_log(f"FastBatchCopy v{VERSION} 就绪。请选择源目录和目标目录后开始复制。")
        self._append_log("提示: 大量小文件场景下，高线程数可显著提升复制速度。")
        self._append_log("")

    # ── 浏览目录 ──
    def _browse_dir(self, line_edit: QLineEdit):
        d = QFileDialog.getExistingDirectory(self, "选择目录", line_edit.text())
        if d:
            line_edit.setText(d)

    # ── 日志 ──
    def _append_log(self, msg: str):
        self.log_panel.appendPlainText(msg)
        self.log_panel.verticalScrollBar().setValue(
            self.log_panel.verticalScrollBar().maximum()
        )

    # ── 开始 ──
    def _on_start(self):
        src = self.src_edit.text().strip()
        dst = self.dst_edit.text().strip()

        if not src or not dst:
            self._append_log("[错误] 请先选择源目录和目标目录。")
            return

        if not os.path.isdir(src):
            self._append_log(f"[错误] 源目录不存在: {src}")
            return

        if os.path.abspath(dst).startswith(os.path.abspath(src) + os.sep):
            self._append_log("[错误] 目标目录不能位于源目录内部。")
            return

        threads = self.threads_spin.value()
        dry = self.dry_check.isChecked()

        self._set_running(True)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("扫描中...")
        self.stats_label.setText("正在扫描目录结构...")

        self.worker = CopyWorker(src, dst, threads, dry)
        self.worker.signal_log.connect(self._append_log)
        self.worker.signal_scan_done.connect(self._on_scan_done)
        self.worker.signal_progress.connect(self._on_progress)
        self.worker.signal_finished.connect(self._on_finished)
        self.worker.signal_error.connect(self._on_error)
        self.worker.start()

    # ── 停止 ──
    def _on_stop(self):
        if self.worker and self.worker.isRunning():
            self._append_log("[停止] 正在请求停止...")
            self.worker.request_stop()
            self.stop_btn.setEnabled(False)

    # ── 扫描完成回调 ──
    @Slot(int, int, int, dict, dict)
    def _on_scan_done(self, total, dir_count, total_size, dir_files, dir_sizes):
        self._append_log("")

    # ── 进度回调 ──
    @Slot(int, int, int, float, int, float)
    def _on_progress(self, done, total, copied_bytes, speed, fails, eta):
        pct = done / total * 100 if total > 0 else 0
        self.progress_bar.setValue(int(pct))
        self.progress_bar.setFormat(f"{pct:.1f}%")

        self.stats_label.setText(
            f"文件: {done:,} / {total:,}    │    "
            f"{human_size(copied_bytes)}    │    "
            f"速度: {speed:.1f} MB/s    │    "
            f"失败: {fails}    │    "
            f"ETA: {eta:.0f}s"
        )

        self.setWindowTitle(f"FastBatchCopy - {int(pct)}%")

    # ── 错误回调 ──
    @Slot(str, str)
    def _on_error(self, name, err):
        self._append_log(f"  [失败] {name}: {err}")

    # ── 完成回调 ──
    @Slot(int, int, float, int)
    def _on_finished(self, success, fail, elapsed, dir_count):
        self._set_running(False)

        if fail == 0 and success > 0:
            self.progress_bar.setValue(100)
            self.progress_bar.setFormat("100%")
            self.setWindowTitle(f"FastBatchCopy - 完成")
            self._append_log("")
            self._append_log(f"全部完成! {success:,} 个文件复制成功, 耗时 {elapsed:.1f}s。")
        elif fail > 0:
            self.setWindowTitle(f"FastBatchCopy - 完成 ({fail} 失败)")
        else:
            self.setWindowTitle(f"FastBatchCopy v{VERSION}")

    # ── UI 状态切换 ──
    def _set_running(self, running: bool):
        self.start_btn.setEnabled(not running)
        self.stop_btn.setEnabled(running)
        self.src_edit.setEnabled(not running)
        self.dst_edit.setEnabled(not running)
        self.src_browse.setEnabled(not running)
        self.dst_browse.setEnabled(not running)
        self.threads_spin.setEnabled(not running)
        self.dry_check.setEnabled(not running)

    # ── 窗口关闭 ──
    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.request_stop()
            self.worker.wait(3000)
        event.accept()


# ─── 入口 ──────────────────────────────────────────────────────

def main():
    # 高 DPI 支持
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")

    app = QApplication(sys.argv)
    app.setApplicationName("FastBatchCopy")
    app.setApplicationVersion(VERSION)
    app.setStyle("Fusion")

    # 深色调色板
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#1e1e2e"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#2e2e42"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#2a2a3c"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#363649"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#00BCD4"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    app.setPalette(palette)

    win = MainWindow()
    win.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
