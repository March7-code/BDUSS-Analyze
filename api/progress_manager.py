# -*- coding: utf-8 -*-
"""
查询进度管理模块
"""

import os
import json

# 使用绝对路径，基于脚本所在目录
_SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRESS_FILE = os.path.join(_SCRIPT_DIR, ".baidu_query_progress.json")


class ProgressManager:
    """进度管理器"""

    @staticmethod
    def save(vcf_path: str, output_file: str, batch_num: int, total_batches: int, error_msg: str = ""):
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
            data = {
                'vcf_path': vcf_path,
                'output_file': output_file,
                'batch_num': batch_num,
                'total_batches': total_batches,
                'error_msg': error_msg
            }
            with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[-] 保存进度失败: {e}")

    @staticmethod
    def load():
        """
        加载查询进度

        Returns:
            (batch_num, vcf_path, output_file, error_msg, total_batches) 或 (None, None, None, None, None)
        """
        try:
            with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return (
                data.get('batch_num'),
                data.get('vcf_path', ''),
                data.get('output_file', ''),
                data.get('error_msg', ''),
                data.get('total_batches', 0)
            )
        except FileNotFoundError:
            pass
        except json.JSONDecodeError:
            pass
        return None, None, None, None, 0

    @staticmethod
    def clear():
        """清除查询进度"""
        try:
            if os.path.exists(PROGRESS_FILE):
                os.remove(PROGRESS_FILE)
                print("[+] 查询进度已清除")
        except Exception as e:
            print(f"[-] 清除进度失败: {e}")

    @staticmethod
    def get_info():
        """获取进度信息（用于显示）"""
        batch_num, vcf_path, output_file, error_msg, total_batches = ProgressManager.load()
        if batch_num:
            return {
                'batch_num': batch_num,
                'vcf_path': vcf_path,
                'output_file': output_file,
                'error_msg': error_msg,
                'total_batches': total_batches
            }
        return None

    @staticmethod
    def check_vcf_match(current_vcf: str, saved_vcf: str) -> bool:
        """
        检查 VCF 文件是否匹配

        Args:
            current_vcf: 当前 VCF 文件路径
            saved_vcf: 保存的 VCF 文件路径

        Returns:
            是否匹配
        """
        current_basename = os.path.basename(current_vcf)
        saved_basename = os.path.basename(saved_vcf)
        return current_basename == saved_basename

    @staticmethod
    def print_resume_info():
        """打印恢复信息"""
        info = ProgressManager.get_info()
        if info:
            print(f"\n[!] 发现已保存的查询进度:")
            print(f"    文件: {os.path.basename(info['vcf_path'])}")
            print(f"    进度: 第 {info['batch_num']}/{info['total_batches']} 批")
            if info['error_msg']:
                print(f"    错误: {info['error_msg']}")
            print(f"    [*] 使用 --resume 参数继续查询")
            return True
        return False


# 保留旧接口兼容性
def save_progress(vcf_path: str, output_file: str, batch_num: int, total_batches: int, error_msg: str = ""):
    """保存查询进度（兼容函数）"""
    ProgressManager.save(vcf_path, output_file, batch_num, total_batches, error_msg)


def load_progress():
    """加载查询进度（兼容函数）"""
    batch_num, vcf_path, output_file, error_msg, _ = ProgressManager.load()
    return batch_num, vcf_path, output_file, error_msg


def clear_progress():
    """清除查询进度（兼容函数）"""
    ProgressManager.clear()
