# -*- coding: utf-8 -*-
"""
VCF 文件读取和结果保存模块
"""

import json
import re
import time
from typing import Dict, List
from datetime import datetime


class VCFReader:
    """VCF 文件读取器"""

    @staticmethod
    def extract_phones(text: str) -> List[str]:
        """从文本中提取手机号"""
        # 匹配 11 位手机号
        pattern = r'1[3-9]\d{9}'
        phones = re.findall(pattern, text)
        return list(set(phones))  # 去重

    @staticmethod
    def read(file_path: str) -> Dict[str, str]:
        """
        读取 VCF 文件，返回 {手机号: 名称} 字典

        Args:
            file_path: VCF 文件路径

        Returns:
            {phone: name} 字典
        """
        phones = {}

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                phones_list = VCFReader.extract_phones(content)

                # 尝试解析 vcard 名称
                vcard_blocks = content.split('BEGIN:VCARD')
                names = {}

                for block in vcard_blocks[1:]:  # 跳过第一个空块
                    # 查找手机号
                    found_phones = VCFReader.extract_phones(block)
                    # 查找名称 (FN 或 N 字段)
                    fn_match = re.search(r'FN;?[^:]*:([^\r\n]+)', block, re.IGNORECASE)
                    if fn_match:
                        name = fn_match.group(1).strip()
                    else:
                        name = ''

                    for phone in found_phones:
                        names[phone] = name

                # 构建返回字典
                for phone in phones_list:
                    phones[phone] = names.get(phone, phone)

        except Exception as e:
            print(f"[-] 读取 VCF 文件失败: {e}")

        return phones

    @staticmethod
    def batch_split(phones: Dict[str, str], batch_size: int) -> List[Dict[str, str]]:
        """
        将手机号字典分批

        Args:
            phones: {phone: name} 字典
            batch_size: 每批数量

        Returns:
            分批后的列表，每批是一个 {phone: name} 字典
        """
        batches = []
        phone_items = list(phones.items())

        for i in range(0, len(phone_items), batch_size):
            batch = dict(phone_items[i:i + batch_size])
            batches.append(batch)

        return batches


class ResultSaver:
    """查询结果保存器"""

    def __init__(self, output_file: str = "baidu_query_results.txt"):
        self.output_file = output_file
        self.results = []

    def add(self, result: Dict, phones: List[str]):
        """添加查询结果"""
        errno = result.get('errno')

        if errno == 0:
            records = result.get('records', [])
            for r in records:
                r['_query_phone'] = r.get('input', 'unknown')
                self.results.append(r)
        else:
            # 失败的查询，记录错误
            for phone in phones:
                self.results.append({
                    '_query_phone': phone,
                    '_error': result.get('show_msg', '未知错误'),
                    '_errno': errno
                })

    def save(self):
        """保存结果到文件"""
        if not self.results:
            print("[!] 没有结果需要保存")
            return

        # 统计
        total = len(self.results)
        success = sum(1 for r in self.results if '_error' not in r)
        failed = total - success

        # 按查询手机号去重
        unique_results = {}
        for r in self.results:
            phone = r.get('_query_phone', 'unknown')
            if phone not in unique_results:
                unique_results[phone] = r
            elif '_error' not in r:
                # 优先保留成功的结果
                unique_results[phone] = r

        unique_results = list(unique_results.values())

        # 写入文件
        with open(self.output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("百度网盘通讯录查询结果\n")
            f.write(f"查询时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")

            f.write(f"总计: {len(unique_results)} 条记录\n")
            f.write(f"成功: {success} 条\n")
            f.write(f"失败: {failed} 条\n\n")

            f.write("-" * 80 + "\n")
            f.write("【成功查询到的用户】\n")
            f.write("-" * 80 + "\n")

            success_count = 0
            for r in unique_results:
                if '_error' not in r:
                    success_count += 1
                    f.write(f"\n[{success_count}] 手机号: {r.get('_query_phone')}\n")
                    f.write(f"  用户名: {r.get('username', 'N/A')}\n")
                    f.write(f"  UK: {r.get('uk', 'N/A')}\n")
                    f.write(f"  头像: {r.get('avatar_url', 'N/A')}\n")
                    if r.get('relation') == 1:
                        f.write(f"  关系: 已关注\n")
                    f.write(f"  原始数据: {json.dumps(r, ensure_ascii=False)}\n")

            f.write("\n" + "-" * 80 + "\n")
            f.write("【查询失败的手机号】\n")
            f.write("-" * 80 + "\n")

            for r in unique_results:
                if '_error' in r:
                    phone = r.get('_query_phone', 'unknown')
                    error = r.get('_error', '未知错误')
                    f.write(f"{phone} - {error}\n")

        print(f"\n[+] 结果已保存到: {self.output_file}")
        print(f"    总计: {len(unique_results)} 条, 成功: {success} 条, 失败: {failed} 条")
