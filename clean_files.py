import os
import sys
import argparse
import logging
from datetime import datetime

def setup_logging(log_file=None):
    """配置日志系统：同时输出到控制台和文件"""
    if not log_file:
        # 默认日志文件名：cleaning_log_年月日_时分秒.txt
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = f"cleaning_log_{timestamp}.txt"
    
    # 获取日志文件的绝对路径
    log_file_path = os.path.abspath(log_file)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file_path, mode='w', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return log_file_path

def clean_directory(target_dir, dry_run=False):
    """
    清洗指定目录：
    1. 递归删除 ._ 开头的隐藏垃圾文件 以及 .DS_Store
    2. 将文件名和目录名中的空格替换为下划线
    """
    target_dir = os.path.abspath(target_dir)
    
    if not os.path.exists(target_dir):
        logging.error(f"目标目录不存在: {target_dir}")
        return

    logging.info(f"开始扫描目录: {target_dir}")
    if dry_run:
        logging.warning("【预览模式】仅显示将要执行的操作，不会修改任何文件。")
    logging.info("-" * 60)

    stats = {"deleted": 0, "renamed_file": 0, "renamed_dir": 0, "errors": 0}

    # 使用 topdown=False (自底向上遍历)
    # 这一点至关重要：必须先处理子目录内的文件和文件夹，最后再重命名父目录。
    # 如果先重命名了父目录，os.walk 正在遍历的子路径就会失效。
    for root, dirs, files in os.walk(target_dir, topdown=False):
        
        # --- 步骤 1: 处理文件 ---
        for filename in files:
            file_path = os.path.join(root, filename)
            
            # 1.1 删除 macOS 产生的垃圾文件
            # 包括: ._ 开头的文件, .DS_Store, 以及 ._.DS_Store
            if filename.startswith("._") or filename == ".DS_Store" or filename == "._.DS_Store":
                if not dry_run:
                    try:
                        # 在删除前再次检查文件是否存在（尽管 os.walk 列出了它）
                        if os.path.exists(file_path):
                            os.remove(file_path)
                            logging.info(f"[删除垃圾文件] {filename}")
                            stats["deleted"] += 1
                    except Exception as e:
                        logging.error(f"[删除失败] {file_path}: {e}")
                        stats["errors"] += 1
                else:
                    logging.info(f"[待删除] {filename}")
                
                # 如果文件是垃圾文件，无论是否删除成功，都不应该进入重命名流程
                # 直接跳过当前循环，处理下一个文件
                continue

            # 1.2 重命名带空格的文件 (仅针对非 ._ 文件)
            if " " in filename:
                new_filename = filename.replace(" ", "_")
                new_path = os.path.join(root, new_filename)
                
                # 检查目标文件名是否已存在
                if os.path.exists(new_path):
                    logging.warning(f"[跳过重命名] 目标已存在: {new_filename}")
                    continue

                if not dry_run:
                    try:
                        os.rename(file_path, new_path)
                        logging.info(f"[重命名文件] {filename} -> {new_filename}")
                        stats["renamed_file"] += 1
                    except Exception as e:
                        logging.error(f"[重命名失败] {file_path}: {e}")
                        stats["errors"] += 1
                else:
                    logging.info(f"[待重命名文件] {filename} -> {new_filename}")

        # --- 步骤 2: 处理目录 ---
        for dirname in dirs:
            if " " in dirname:
                old_path = os.path.join(root, dirname)
                new_dirname = dirname.replace(" ", "_")
                new_path = os.path.join(root, new_dirname)

                if os.path.exists(new_path):
                    logging.warning(f"[跳过重命名] 目标目录已存在: {new_dirname}")
                    continue

                if not dry_run:
                    try:
                        os.rename(old_path, new_path)
                        logging.info(f"[重命名目录] {dirname} -> {new_dirname}")
                        stats["renamed_dir"] += 1
                    except Exception as e:
                        logging.error(f"[重命名失败] {old_path}: {e}")
                        stats["errors"] += 1
                else:
                    logging.info(f"[待重命名目录] {dirname} -> {new_dirname}")

    logging.info("-" * 60)
    logging.info(f"处理完成! 统计: 删除={stats['deleted']}, 重命名文件={stats['renamed_file']}, 重命名目录={stats['renamed_dir']}, 错误={stats['errors']}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="通用文件清洗工具：删除 Mac 隐藏文件并修复空格命名")
    parser.add_argument("dir", help="需要清洗的目标目录路径")
    parser.add_argument("--dry-run", action="store_true", help="预览模式：仅打印操作，不执行修改")
    parser.add_argument("--log", help="指定日志文件保存路径 (默认保存在当前目录)", default=None)

    # 如果用户没有输入参数，显示帮助信息
    if len(sys.argv) == 1:
        parser.print_help(sys.stderr)
        sys.exit(1)

    args = parser.parse_args()
    
    # 初始化日志
    log_path = setup_logging(args.log)
    print(f"日志文件将保存至: {log_path}")
    
    clean_directory(args.dir, args.dry_run)