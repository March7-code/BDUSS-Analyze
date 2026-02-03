#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
百度网盘通讯录查询 - 主程序

功能:
1. 从 VCF 文件读取手机号
2. 批量查询（支持分批处理）
3. 保存查询结果到数据库和文件
4. 断点续传支持
"""

import re
import time
from typing import Dict, List
from baidu_config import *
from baidu_db import BaiduUserDatabase
from baidu_help import print_all, print_quick
from baidu_query_api import *
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False


PROGRESS_FILE = ".baidu_query_progress.txt"


class ResultSaver:
    """查询结果保存器"""

    def __init__(self, output_file: str = OUTPUT_FILE):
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
                    '_error': True,
                    'errno': errno,
                    'errmsg': result.get('show_msg', result.get('errmsg', '未知错误'))
                })

    def save(self):
        """保存所有结果到文件"""
        with open(self.output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("百度网盘通讯录查询结果\n")
            f.write(f"查询时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")

            # 统计
            total = len(self.results)
            success_count = len([r for r in self.results if not r.get('_error', False)])
            error_count = total - success_count

            f.write(f"总计: {total} 条记录\n")
            f.write(f"成功: {success_count} 条\n")
            f.write(f"失败: {error_count} 条\n\n")
            f.write("-" * 80 + "\n\n")

            # 成功的结果
            f.write("【成功查询到的用户】\n\n")
            for r in self.results:
                if r.get('_error', False):
                    continue

                phone = r.get('_query_phone', 'N/A')
                uk = r.get('uk', 'N/A')
                uname = r.get('uname', 'N/A')
                nickname = r.get('nick_name', 'N/A')
                remark = r.get('remark', 'N/A')
                display_name = r.get('display_name', 'N/A')
                avatar_url = r.get('avatar_url', 'N/A')
                intro = r.get('intro', 'N/A')
                is_wangpan = '是' if r.get('wangpan_user') else '否'
                is_follow = '是' if r.get('follow_flag') == 1 else '否'
                is_black = '是' if r.get('black_flag') == 1 else '否'
                securemobil = r.get('securemobil', 'N/A')
                secureemail = r.get('secureemail', 'N/A')
                user_type = r.get('type', 'N/A')

                f.write(f"手机号: {phone}\n")
                f.write(f"  用户ID (uk): {uk}\n")
                f.write(f"  用户名: {uname}\n")
                f.write(f"  昵称: {nickname}\n")
                if remark != 'N/A':
                    f.write(f"  备注: {remark}\n")
                if display_name != 'N/A':
                    f.write(f"  显示名: {display_name}\n")
                if avatar_url != 'N/A':
                    f.write(f"  头像: {avatar_url}\n")
                if intro != 'N/A':
                    f.write(f"  简介: {intro}\n")
                f.write(f"  网盘用户: {is_wangpan}\n")
                f.write(f"  已关注: {is_follow}\n")
                f.write(f"  已拉黑: {is_black}\n")
                if securemobil != 'N/A':
                    f.write(f"  手机号: {securemobil}\n")
                if secureemail != 'N/A':
                    f.write(f"  邮箱: {secureemail}\n")
                f.write(f"  类型: {user_type}\n")
                f.write("\n")

            # 失败的结果
            error_results = [r for r in self.results if r.get('_error', False)]
            if error_results:
                f.write("-" * 80 + "\n\n")
                f.write("【查询失败的手机号】\n\n")
                for r in error_results:
                    phone = r.get('_query_phone', 'N/A')
                    errmsg = r.get('errmsg', '未知错误')
                    f.write(f"{phone} - {errmsg}\n")

        print(f"\n[+] 结果已保存到: {self.output_file}")
        print(f"    总计: {total} 条, 成功: {success_count} 条, 失败: {error_count} 条")


class VCFReader:
    """VCF 文件读取器"""

    @staticmethod
    def read(file_path: str) -> Dict[str, str]:
        """
        从 VCF 文件读取手机号

        Args:
            file_path: VCF 文件路径

        Returns:
            手机号字典 {phone: phone}
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 匹配各种格式的手机号
        phones = re.findall(r'TEL[^:]*:(\d+)', content, re.IGNORECASE)

        # 去重并保持顺序
        seen = set()
        phones_dict = {}
        for phone in phones:
            # 去掉可能的分隔符
            phone = phone.replace('-', '').replace(' ', '')
            if phone and phone not in seen:
                seen.add(phone)
                phones_dict[phone] = phone

        return phones_dict

    @staticmethod
    def batch_split(phones: Dict[str, str], batch_size: int) -> List[Dict[str, str]]:
        """
        将手机号字典分批

        Args:
            phones: 手机号字典 {phone: name}
            batch_size: 每批数量

        Returns:
            分批后的列表
        """
        batches = []
        phone_items = list(phones.items())

        for i in range(0, len(phone_items), batch_size):
            batch = dict(phone_items[i:i + batch_size])
            batches.append(batch)

        return batches


def save_progress(vcf_path: str, output_file: str, batch_num: int, total_batches: int, error_msg: str):
    """保存进度到文件"""
    with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
        f.write(f"vcf_path={vcf_path}\n")
        f.write(f"output_file={output_file or OUTPUT_FILE}\n")
        f.write(f"batch_num={batch_num}\n")
        f.write(f"total_batches={total_batches}\n")
        f.write(f"error_msg={error_msg}\n")
        f.write(f"timestamp={int(time.time())}\n")


def load_progress():
    """从文件加载进度"""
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


def print_resume_command(vcf_path: str, output_file: str, batch_num: int):
    """打印继续查询的命令"""
    output = output_file or OUTPUT_FILE
    print(f"\n[*] 从第 {batch_num} 批继续查询，请使用:")
    print(f"    python baidu_query.py vcf {vcf_path} {output} --start {batch_num}")


class ContactQuery:
    """通讯录查询器"""

    def __init__(self, api: BaiduContactsAPI, batch_size: int = BATCH_SIZE,
                 db_path: str = "baidu_users.db", use_db: bool = True):
        self.api = api
        self.batch_size = batch_size
        self.saver = None
        self.use_db = use_db
        self.db = BaiduUserDatabase(db_path) if use_db else None

    def query_vcf(self, vcf_path: str, output_file: str = None, start_batch: int = 1):
        """
        查询 VCF 文件中的所有手机号

        Args:
            vcf_path: VCF 文件路径
            output_file: 输出文件路径（可选，默认使用配置）
            start_batch: 从第几批开始查询（默认1，用于断点续传）

        Returns:
            ResultSaver 结果保存器
        """
        # 读取 VCF
        print(f"\n[*] 读取 VCF 文件: {vcf_path}")
        phones = VCFReader.read(vcf_path)
        print(f"[+] 读取到 {len(phones)} 个手机号")

        if not phones:
            print("[-] 没有找到手机号")
            return None

        # 分批
        batches = VCFReader.batch_split(phones, self.batch_size)
        total_batches = len(batches)
        print(f"[*] 分成 {total_batches} 批，每批最多 {self.batch_size} 个")

        if start_batch > total_batches:
            print(f"[-] 起始批次 {start_batch} 超过总批次数 {total_batches}")
            return None

        if start_batch > 1:
            print(f"[*] 从第 {start_batch} 批开始查询")

        # 初始化结果保存器
        self.saver = ResultSaver(output_file or OUTPUT_FILE)

        # 逐批查询
        total_users = 0
        total_not_found = 0

        # 使用切片从指定批次开始
        batches_to_process = batches[start_batch - 1:]
        completed_batches = start_batch - 1

        if TQDM_AVAILABLE:
            iterator = tqdm(enumerate(batches_to_process, start=start_batch),
                           desc="查询进度", unit="批",
                           total=total_batches,
                           initial=start_batch - 1,
                           bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]')
            for batch_idx, batch in iterator:
                phone_list = list(batch.keys())

                try:
                    result = self.api.query_contacts(batch)

                    if result.get('errno') == 0:
                        records = result.get('records', [])
                        found_phones = set()
                        for r in records:
                            found_phones.add(r.get('input', ''))

                        # 统计找到和未找到
                        found_count = len(records)
                        not_found_count = len(phone_list) - len(found_phones)

                        total_users += found_count
                        total_not_found += not_found_count
                        iterator.set_postfix_str(f"找到:{total_users} 未找到:{total_not_found}")

                        # 保存结果
                        self.saver.add(result, phone_list)

                        # 保存到数据库
                        if self.db:
                            for phone in phone_list:
                                for r in records:
                                    if r.get('input') == phone or str(r.get('securemobil', '')) == phone:
                                        self.db.insert_or_update_user(r, phone)
                                        break

                        # 记录查询历史
                        if self.db:
                            self.db.log_query("vcf_batch", f"{len(phone_list)} phones", True)

                        completed_batches = batch_idx

                    else:
                        # API错误（认证失败、限流等）- 立即停止
                        error_msg = result.get('show_msg', result.get('errmsg', '未知错误'))
                        iterator.close()

                        # 保存当前批次的错误
                        for phone in phone_list:
                            self.saver.results.append({
                                '_query_phone': phone,
                                '_error': True,
                                'errno': result.get('errno'),
                                'errmsg': error_msg
                            })

                        # 保存进度
                        save_progress(vcf_path, output_file, batch_idx, total_batches, error_msg)

                        print(f"\n[-] 第 {batch_idx} 批发生错误: {error_msg}")
                        print_resume_command(vcf_path, output_file, batch_idx)
                        self.saver.save()
                        return self.saver

                except Exception as e:
                    # 网络错误 - 立即停止
                    error_type = type(e).__name__
                    error_msg = f"{error_type}: {str(e)[:50]}"
                    iterator.close()

                    # 标记这批全部失败
                    for phone in phone_list:
                        self.saver.results.append({
                            '_query_phone': phone,
                            '_error': True,
                            'errno': -1,
                            'errmsg': error_msg
                        })

                    # 保存进度
                    save_progress(vcf_path, output_file, batch_idx, total_batches, error_msg)

                    print(f"\n[-] 第 {batch_idx} 批发生网络错误: {error_msg}")
                    print_resume_command(vcf_path, output_file, batch_idx)
                    self.saver.save()
                    return self.saver

                # 避免请求过快
                time.sleep(REQUEST_DELAY)

        else:
            # 降级到普通输出
            for i, batch in enumerate(batches_to_process, start=start_batch):
                phone_list = list(batch.keys())
                print(f"查询第 {i}/{total_batches} 批...")

                try:
                    result = self.api.query_contacts(batch)

                    if result.get('errno') == 0:
                        records = result.get('records', [])
                        found_phones = set()
                        for r in records:
                            found_phones.add(r.get('input', ''))

                        found_count = len(records)
                        not_found_count = len(phone_list) - len(found_phones)

                        total_users += found_count
                        total_not_found += not_found_count
                        print(f"  找到 {found_count} 个用户, 未找到 {not_found_count} 个")

                        self.saver.add(result, phone_list)

                        # 保存到数据库
                        if self.db:
                            for phone in phone_list:
                                for r in records:
                                    if r.get('input') == phone or str(r.get('securemobil', '')) == phone:
                                        self.db.insert_or_update_user(r, phone)
                                        break

                        if self.db:
                            self.db.log_query("vcf_batch", f"{len(phone_list)} phones", True)

                        completed_batches = i

                    else:
                        total_error += len(phone_list)
                        error_msg = result.get('show_msg', result.get('errmsg', '未知错误'))

                        for phone in phone_list:
                            self.saver.results.append({
                                '_query_phone': phone,
                                '_error': True,
                                'errno': result.get('errno'),
                                'errmsg': error_msg
                            })

                        save_progress(vcf_path, output_file, i, total_batches, error_msg)
                        print(f"  错误: {error_msg}")
                        print_resume_command(vcf_path, output_file, i)
                        self.saver.save()
                        return self.saver

                except Exception as e:
                    error_type = type(e).__name__
                    error_msg = f"{error_type}: {str(e)[:50]}"

                    for phone in phone_list:
                        self.saver.results.append({
                            '_query_phone': phone,
                            '_error': True,
                            'errno': -1,
                            'errmsg': error_msg
                        })

                    save_progress(vcf_path, output_file, i, total_batches, error_msg)
                    print(f"  网络错误: {error_msg}")
                    print_resume_command(vcf_path, output_file, i)
                    self.saver.save()
                    return self.saver

                time.sleep(REQUEST_DELAY)

        # 查询完成，删除进度文件
        import os
        if os.path.exists(PROGRESS_FILE):
            os.remove(PROGRESS_FILE)

        # 打印统计
        print(f"\n查询完成:")
        print(f"  找到用户: {total_users} 个")
        print(f"  未找到: {total_not_found} 个手机号")

        # 保存结果
        self.saver.save()
        return self.saver

    def query_phones(self, phones: Dict[str, str], output_file: str = None) -> ResultSaver:
        """
        查询手机号字典

        Args:
            phones: 手机号字典 {phone: name}
            output_file: 输出文件路径（可选）

        Returns:
            ResultSaver 结果保存器
        """
        batches = VCFReader.batch_split(phones, self.batch_size)

        self.saver = ResultSaver(output_file or OUTPUT_FILE)

        total_users = 0
        total_not_found = 0
        total_error = 0

        if TQDM_AVAILABLE:
            iterator = tqdm(batches, desc="查询进度", unit="批",
                           bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]')
            for batch in iterator:
                phone_list = list(batch.keys())

                try:
                    result = self.api.query_contacts(batch)
                    self.saver.add(result, phone_list)

                    # 保存到数据库
                    if self.db and result.get('errno') == 0:
                        records = result.get('records', [])
                        for phone in phone_list:
                            for r in records:
                                if r.get('input') == phone or str(r.get('securemobil', '')) == phone:
                                    self.db.insert_or_update_user(r, phone)
                                    break

                    if result.get('errno') == 0:
                        records = result.get('records', [])
                        found_phones = set()
                        for r in records:
                            found_phones.add(r.get('input', ''))
                        not_found_count = len(phone_list) - len(found_phones)

                        total_users += len(records)
                        total_not_found += not_found_count
                        iterator.set_postfix_str(f"找到:{total_users} 未找到:{total_not_found}")
                    else:
                        total_error += len(phone_list)
                        error_msg = result.get('show_msg', result.get('errmsg', '未知错误'))
                        iterator.set_postfix_str(f"错误: {error_msg[:20]}")

                except Exception as e:
                    total_error += len(phone_list)
                    error_type = type(e).__name__
                    self.saver.add({'errno': -1, 'show_msg': f"{error_type}: {str(e)[:50]}"}, phone_list)
                    iterator.set_postfix_str(f"网络错误: {total_error}")

                time.sleep(REQUEST_DELAY)
        else:
            # 降级到普通输出
            for i, batch in enumerate(batches, 1):
                phone_list = list(batch.keys())
                print(f"查询第 {i}/{len(batches)} 批...")

                try:
                    result = self.api.query_contacts(batch)
                    self.saver.add(result, phone_list)

                    # 保存到数据库
                    if self.db and result.get('errno') == 0:
                        records = result.get('records', [])
                        for phone in phone_list:
                            for r in records:
                                if r.get('input') == phone or str(r.get('securemobil', '')) == phone:
                                    self.db.insert_or_update_user(r, phone)
                                    break

                    if result.get('errno') == 0:
                        records = result.get('records', [])
                        found_phones = set()
                        for r in records:
                            found_phones.add(r.get('input', ''))
                        not_found_count = len(phone_list) - len(found_phones)

                        total_users += len(records)
                        total_not_found += not_found_count
                        print(f"  找到 {len(records)} 个用户, 未找到 {not_found_count} 个")
                    else:
                        total_error += len(phone_list)
                        error_msg = result.get('show_msg', result.get('errmsg', '未知错误'))
                        print(f"  错误: {error_msg}")

                except Exception as e:
                    total_error += len(phone_list)
                    error_type = type(e).__name__
                    print(f"  网络错误: {error_type}: {str(e)[:50]}")
                    self.saver.add({'errno': -1, 'show_msg': f"{error_type}: {str(e)[:50]}"}, phone_list)

                time.sleep(REQUEST_DELAY)

        # 打印统计
        print(f"\n查询完成:")
        print(f"  找到用户: {total_users} 个")
        print(f"  未找到: {total_not_found} 个手机号")
        if total_error > 0:
            print(f"  错误: {total_error} 个手机号 (网络/API错误)")

        self.saver.save()
        return self.saver


def main():
    """主函数"""
    import sys

    print("=" * 60)
    print("百度网盘通讯录查询工具")
    print("=" * 60)

    # 检查是否有断点续传进度
    resume_batch, resume_vcf, resume_output, resume_error = load_progress()
    if resume_batch:
        print(f"\n[!] 发现已保存的查询进度:")
        print(f"    文件: {resume_vcf}")
        print(f"    停止批次: {resume_batch}")
        print(f"    错误: {resume_error}")
        print(f"[*] 使用 --resume 参数继续查询，或删除 {PROGRESS_FILE} 开始新查询")

    # 初始化 API
    # 检查是否有 --debug 参数
    debug_mode = "--debug" in sys.argv

    api = BaiduContactsAPI(
        bduss=BDUSS,
        stoken=STOKEN,
        cuid=CUID,
        devuid=DEVUID,
        firstlaunchtime=FIRSTLAUNCHTIME,
        pansc=PANPSC,
        bdpp_ndid=BDPP_NDID,
        bdpp_gid=BDPP_GID,
        debug=debug_mode,
    )

    # 初始化查询器
    query = ContactQuery(api, batch_size=BATCH_SIZE)

    if len(sys.argv) > 1:
        cmd = sys.argv[1]

        if cmd == "vcf" and len(sys.argv) > 2:
            vcf_path = sys.argv[2]

            # 解析参数
            output_file = None
            start_batch = 1
            i = 3
            while i < len(sys.argv):
                arg = sys.argv[i]
                if arg == "--start" and i + 1 < len(sys.argv):
                    start_batch = int(sys.argv[i + 1])
                    i += 2
                elif arg == "--resume":
                    if resume_batch:
                        start_batch = resume_batch
                        if resume_output:
                            output_file = resume_output
                    i += 1
                elif not arg.startswith("--"):
                    output_file = arg
                    i += 1
                else:
                    i += 1

            query.query_vcf(vcf_path, output_file, start_batch)

        elif cmd == "phone" and len(sys.argv) > 2:
            phone = sys.argv[2]
            output_file = sys.argv[3] if len(sys.argv) > 3 else None
            query.query_phones({phone: phone}, output_file)

        elif cmd == "batch":
            # 从标准输入读取手机号列表
            print("[*] 请输入手机号（每行一个，输入空行结束）:")
            phones = {}
            while True:
                line = input().strip()
                if not line:
                    break
                phones[line] = line
            query.query_phones(phones)

        elif cmd == "search" and len(sys.argv) > 2:
            # 搜索用户（用户名/手机号/UK）
            keyword = sys.argv[2]
            print(f"[*] 搜索用户: {keyword}")

            try:
                result = api.search_user(keyword)

                if result.get('errno') == 0:
                    records = result.get('records', [])
                    print(f"[+] 成功! 找到 {len(records)} 个用户")

                    # 保存到数据库
                    db = BaiduUserDatabase()
                    new_count = db.insert_users_batch(records, keyword)
                    print(f"[+] 数据库: 新增 {new_count} 条，更新 {len(records) - new_count} 条")
                    db.log_query("search", keyword, len(records), True)
                    db.close()

                    # 同时保存到文件
                    saver = ResultSaver('baidu_search_results.txt')
                    for r in records:
                        r['_query_keyword'] = keyword
                        saver.results.append(r)
                    saver.save()
                else:
                    print(f"[-] 失败: {result.get('show_msg', result.get('errmsg', '未知错误'))}")
                    # 记录失败历史
                    db = BaiduUserDatabase()
                    db.log_query("search", keyword, 0, False, result.get('show_msg', result.get('errmsg')))
                    db.close()
            except Exception as e:
                print(f"[-] 请求异常: {e}")

        elif cmd == "stats":
            # 显示数据库统计
            db = BaiduUserDatabase()
            db.print_stats()
            db.close()

        elif cmd == "db" and len(sys.argv) > 2:
            # 数据库查询
            sub_cmd = sys.argv[2]
            db = BaiduUserDatabase()

            if sub_cmd == "search" and len(sys.argv) > 3:
                keyword = sys.argv[3]
                results = db.search_all(keyword)
                print(f"\n[*] 本地搜索 '{keyword}' 找到 {len(results)} 条结果:\n")
                for r in results[:20]:  # 最多显示20条
                    print(f"  {r['phone']} -> {r['uname'] or 'N/A'} ({r['nick_name'] or 'N/A'})")
                if len(results) > 20:
                    print(f"  ... 还有 {len(results) - 20} 条")

            elif sub_cmd == "phone" and len(sys.argv) > 3:
                phone = sys.argv[3]
                result = db.search_by_phone(phone)
                if result:
                    print(f"\n[*] 手机号 {phone}:")
                    print(f"  用户ID: {result['uk']}")
                    print(f"  用户名: {result['uname'] or 'N/A'}")
                    print(f"  昵称: {result['nick_name'] or 'N/A'}")
                    print(f"  邮箱: {result['secureemail'] or 'N/A'}")
                    print(f"  查询次数: {result['query_count']}")
                    print(f"  首次查询: {result['first_query_time']}")
                else:
                    print(f"\n[-] 手机号 {phone} 未找到")

            elif sub_cmd == "export":
                output_file = sys.argv[3] if len(sys.argv) > 3 else "baidu_export.txt"
                db.export_to_txt(output_file)

            elif sub_cmd == "history":
                limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20
                history = db.get_query_history(limit)
                print(f"\n[*] 最近 {len(history)} 条查询记录:\n")
                for h in history:
                    status = "成功" if h['success'] else "失败"
                    print(f"  {h['query_time']} | {h['query_type']} | {h['query_keyword']} | {status}")

            elif sub_cmd == "uk" and len(sys.argv) > 3:
                uk = int(sys.argv[3])
                results = db.search_by_uk(uk)
                print(f"\n[*] 用户ID {uk} 的手机号 ({len(results)} 个):")
                for r in results:
                    print(f"  {r['phone']} - 查询于 {r['first_query_time']}")

            else:
                print("\n数据库子命令:")
                print("  python baidu_query.py db search <关键词>  - 本地搜索")
                print("  python baidu_query.py db phone <手机号>   - 按手机号查询")
                print("  python baidu_query.py db uk <用户ID>      - 按用户ID查询所有手机号")
                print("  python baidu_query.py db export [文件]    - 导出数据库")
                print("  python baidu_query.py db history [数量]  - 查询历史")

            db.close()

        elif cmd == "help":
            print_all()

        else:
            print_quick()

    else:
        # 无参数
        print_quick()
        print("\n使用 'python baidu_query.py help' 查看详细帮助")


if __name__ == "__main__":
    main()
