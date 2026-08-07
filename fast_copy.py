"""
高性能多线程递归文件复制工具 (FastBatchCopy)
即开即用的 Windows 命令行工具，支持高并发多线程批量文件复制。
"""

import os
import shutil
import time
import sys
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

VERSION = "1.0.0"
DEFAULT_THREADS = 128


def set_console_title(title: str):
    """设置 Windows 控制台窗口标题"""
    if os.name == "nt":
        os.system(f"title {title}")


def list_dirs(root: str, prefix: str = ""):
    """递归打印目录树结构"""
    try:
        entries = sorted(os.listdir(root))
    except PermissionError:
        print(f"{prefix}[权限不足]")
        return
    dirs = [e for e in entries if os.path.isdir(os.path.join(root, e))]
    files = [e for e in entries if os.path.isfile(os.path.join(root, e))]
    for d in dirs:
        sub = os.path.join(root, d)
        try:
            sub_count = sum(1 for _ in os.scandir(sub) if _.is_file())
        except Exception:
            sub_count = "?"
        print(f"{prefix}{d}/ ({sub_count} 文件)")
        list_dirs(sub, prefix + "  ")
    if not dirs and not files:
        print(f"{prefix}(空)")


def collect_files(src: str, dst: str):
    """递归收集所有待复制的 (src_file, dst_file) 对"""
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
    """复制单个文件，返回 (文件名, 是否成功, 错误信息, 字节数)"""
    try:
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        size = os.path.getsize(src_path)
        shutil.copy2(src_path, dst_path)
        return (os.path.basename(src_path), True, "", size)
    except Exception as e:
        return (os.path.basename(src_path), False, str(e), 0)


def human_size(nbytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def main():
    set_console_title(f"FastBatchCopy v{VERSION}")

    parser = argparse.ArgumentParser(
        prog="FastBatchCopy",
        description=f"FastBatchCopy v{VERSION} - 高性能多线程递归文件复制工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  FastBatchCopy <源目录> <目标目录>           递归复制全部文件
  FastBatchCopy <源目录> <目标目录> -t 256    使用 256 线程
  FastBatchCopy <源目录> <目标目录> --dry     预演模式(不实际复制)
  FastBatchCopy --list <目录>                 仅列出目录树结构

说明:
  自动递归扫描源目录下所有子目录，保持原始目录结构复制到目标。
  使用多线程并发 I/O，对大量小文件场景有显著加速效果。
        """,
    )
    parser.add_argument("src", nargs="?", help="源目录路径")
    parser.add_argument("dst", nargs="?", help="目标目录路径")
    parser.add_argument("-t", "--threads", type=int, default=DEFAULT_THREADS,
                        help=f"并发线程数 (默认 {DEFAULT_THREADS})")
    parser.add_argument("--dry", action="store_true",
                        help="预演模式：扫描并显示统计信息，但不实际复制")
    parser.add_argument("--list", metavar="DIR",
                        help="仅列出指定目录的递归树结构")
    parser.add_argument("-v", "--version", action="version",
                        version=f"FastBatchCopy v{VERSION}")

    args = parser.parse_args()

    # --- 列出目录树模式 ---
    if args.list:
        target = os.path.abspath(args.list)
        if not os.path.isdir(target):
            print(f"错误: 目录不存在: {target}")
            sys.exit(1)
        print(f"目录树: {target}")
        list_dirs(target)
        return

    # --- 复制模式 ---
    if not args.src or not args.dst:
        parser.print_help()
        sys.exit(1)

    src = os.path.abspath(args.src)
    dst = os.path.abspath(args.dst)

    if not os.path.isdir(src):
        print(f"错误: 源目录不存在: {src}")
        sys.exit(1)

    if os.path.abspath(dst).startswith(os.path.abspath(src) + os.sep):
        print("错误: 目标目录不能位于源目录内部")
        sys.exit(1)

    mode_label = "预演模式" if args.dry else "复制模式"
    print(f"FastBatchCopy v{VERSION} ({mode_label})")
    print(f"  源目录:   {src}")
    print(f"  目标目录: {dst}")
    print(f"  线程数:   {args.threads}")
    print()

    # 递归扫描
    print("正在递归扫描目录结构...")
    t0 = time.time()
    tasks, dir_count = collect_files(src, dst)
    t_scan = time.time() - t0

    total = len(tasks)
    if total == 0:
        print("源目录下没有找到任何文件。")
        return

    total_size = sum(os.path.getsize(s) for s, _ in tasks)
    print(f"扫描完成 (耗时 {t_scan:.1f}s):")
    print(f"  子目录数: {dir_count}")
    print(f"  文件总数: {total:,}")
    print(f"  数据总量: {human_size(total_size)}")
    print()

    # 列出各子目录的文件分布
    dir_file_map: dict[str, int] = {}
    dir_size_map: dict[str, int] = {}
    for s, _ in tasks:
        rel = os.path.relpath(os.path.dirname(s), src)
        dir_file_map[rel] = dir_file_map.get(rel, 0) + 1
        dir_size_map[rel] = dir_size_map.get(rel, 0) + os.path.getsize(s)

    print("子目录分布:")
    for rel in sorted(dir_file_map.keys()):
        label = rel if rel != "." else "(根目录)"
        print(f"  {label}: {dir_file_map[rel]:,} 文件, {human_size(dir_size_map[rel])}")
    print()

    if args.dry:
        print("[预演模式] 不执行实际复制。")
        return

    # 确认
    if total_size > 1024**3:  # > 1GB 时确认
        ans = input(f"即将复制 {human_size(total_size)} 数据，继续? (Y/n): ").strip().lower()
        if ans and ans != "y":
            print("已取消。")
            return

    # 多线程复制
    print("开始复制...")
    set_console_title(f"FastBatchCopy - 复制中 {total:,} 文件")
    done_count = 0
    fail_count = 0
    copied_bytes = 0
    errors = []
    t_start = time.time()
    last_report = t_start

    with ThreadPoolExecutor(max_workers=args.threads) as pool:
        futures = {
            pool.submit(copy_one, s, d): (s, d) for s, d in tasks
        }

        for future in as_completed(futures):
            name, ok, err, fsize = future.result()
            done_count += 1
            if ok:
                copied_bytes += fsize
            else:
                fail_count += 1
                errors.append((name, err))

            now = time.time()
            if now - last_report >= 1.0 or done_count == total:
                elapsed = now - t_start
                speed_mb = copied_bytes / (1024**2) / elapsed if elapsed > 0 else 0
                pct = done_count / total * 100
                eta = (elapsed / done_count * (total - done_count)) if done_count > 0 else 0
                bar_len = 30
                filled = int(bar_len * done_count // total)
                bar = "█" * filled + "░" * (bar_len - filled)
                set_console_title(f"FastBatchCopy - {pct:.0f}% {done_count:,}/{total:,}")
                print(f"\r  {bar} {pct:5.1f}% | "
                      f"{done_count:,}/{total:,} | "
                      f"{human_size(copied_bytes)} | "
                      f"{speed_mb:.1f} MB/s | "
                      f"失败:{fail_count} | "
                      f"ETA:{eta:.0f}s", end="", flush=True)
                last_report = now

    elapsed_total = time.time() - t_start
    print()
    print()
    print(f"=== 复制完成 ===")
    print(f"  子目录数: {dir_count}")
    print(f"  文件总数: {total:,}")
    print(f"  成功:     {total - fail_count:,}")
    print(f"  失败:     {fail_count:,}")
    print(f"  数据总量: {human_size(total_size)}")
    print(f"  总耗时:   {elapsed_total:.1f}s")
    print(f"  平均速度: {human_size(int(total_size / elapsed_total))}/s")
    print(f"  文件吞吐: {total / elapsed_total:.0f} 文件/秒")

    set_console_title(f"FastBatchCopy - 完成 ({total:,} 文件)")

    if errors:
        print(f"\n--- 失败文件 (最多显示前20个) ---")
        for name, err in errors[:20]:
            print(f"  {name}: {err}")
        if len(errors) > 20:
            print(f"  ... 还有 {len(errors) - 20} 个失败文件")

    print()
    input("按回车键退出...")


if __name__ == "__main__":
    main()
