# -*- coding: utf-8 -*-
"""
查询进度管理模块
"""
import os

# 使用绝对路径，基于脚本所在目录
_SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRESS_FILE = os.path.join(_SCRIPT_DIR, ".baidu_query_progress.txt")


def save_progress(vcf_path: str, output_file: str, batch_num: int, total_batches: int, error_msg: str = ""):
    """
    保存查询进度

    Args:
        vcf_path: VCF 文件路径
        output_file: 输出文件路径
        batch_num: 当前批次号
        total_batches: 总批次数
        error_msg: 错误信息
    """
    try:
        with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
            f.write(f"vcf_path={vcf_path}\n")
            f.write(f"output_file={output_file}\n")
            f.write(f"batch_num={batch_num}\n")
            f.write(f"total_batches={total_batches}\n")
            f.write(f"error_msg={error_msg}\n")
    except Exception as e:
        print(f"[-] 保存进度失败: {e}")


def load_progress():
    """
    加载查询进度

    Returns:
        (batch_num, vcf_path, output_file, error_msg) 或 (None, None, None, None)
    """
    try:
        with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
            data = {}
            for line in f:
                if '=' in line:
                    key, value = line.strip().split('=', 1)
                    data[key] = value
        if 'batch_num' in data:
            return int(data['batch_num']), data.get('vcf_path', ''), data.get('output_file', ''), data.get('error_msg', '')
    except FileNotFoundError:
        pass
    return None, None, None, None


def clear_progress():
    """清除查询进度"""
    import os
    try:
        if os.path.exists(PROGRESS_FILE):
            os.remove(PROGRESS_FILE)
            print("[+] 查询进度已清除")
    except Exception as e:
        print(f"[-] 清除进度失败: {e}")


def print_resume_command(vcf_path: str, output_file: str, batch_num: int):
    """打印继续查询的命令"""
    output = output_file or "baidu_query_results.txt"
    print(f"\n[*] 从第 {batch_num} 批继续查询，请使用:")
    print(f"    python baidu_query.py vcf {vcf_path} {output} --start {batch_num}")
