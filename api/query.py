# -*- coding: utf-8 -*-
"""
查询器模块
"""

import time
from typing import Dict, Optional

from .vcf import VCFReader, ResultSaver
from .progress_manager import save_progress, clear_progress

# 导入配置
try:
    from baidu_config import REQUEST_DELAY
except ImportError:
    REQUEST_DELAY = 0.2

try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False


class ContactQuery:
    """通讯录查询器"""

    def __init__(self, api, batch_size: int = 20, db_path: str = "baidu_user.db", use_db: bool = True,
                 pansc_from_db: bool = False, threads: int = 1):
        """
        初始化查询器

        Args:
            api: BaiduContactsAPI 实例
            batch_size: 每批查询数量
            db_path: 数据库路径
            use_db: 是否使用数据库
            pansc_from_db: 当前 PANPSC 是否来自数据库（用于失败时回退登录）
            threads: 并发线程数（默认1，>1 仅用于 vcf/phones 的批次并发请求）
        """
        self.api = api
        self.batch_size = batch_size
        self.saver = None
        self.use_db = use_db
        self._pansc_from_db = pansc_from_db
        self._request_count = 0
        self._had_success = False
        self.threads = max(1, int(threads))

        # 延迟导入数据库模块（避免循环依赖）
        if use_db:
            from baidu_db import BaiduUserDatabase
            self.db = BaiduUserDatabase(db_path)
        else:
            self.db = None

    def _mark_success(self):
        self._had_success = True
        self._pansc_from_db = False

    def _save_pansc_if_success(self):
        """查询成功后保存 PANPSC 到数据库"""
        if self.db:
            pansc = self.api.pansc
            if pansc:
                try:
                    self.db.save_pansc(self.api.bduss, self.api.stoken, pansc)
                except Exception as e:
                    print(f"[-] 保存 PANPSC 失败: {e}")

    def _delete_pansc_from_db(self):
        if not self.db:
            return
        try:
            self.db.delete_pansc(self.api.bduss)
        except Exception as e:
            print(f"[-] 删除数据库 PANPSC 失败: {e}")

    def _refresh_pansc_by_login(self) -> bool:
        try:
            self.api.login()
        except Exception as e:
            print(f"[-] 模拟登录失败: {e}")
            return False

        if not self.api.pansc:
            print("[-] 模拟登录未获取到 PANPSC，无法继续自动重试")
            return False
        return True

    def _query_contacts_with_db_pansc_fallback(self, phones: Dict[str, str]) -> Dict:
        """
        仅在“第一次请求”且 PANPSC 来自数据库时：如果查询失败，则删除数据库 PANPSC，走一次模拟登录获取新 PANPSC，并重试一次。
        一旦出现过任意一次成功，本次运行后续不再删除数据库 PANPSC。
        """
        self._request_count += 1
        result = self.api.query_contacts(phones)

        if result.get('errno') == 0:
            self._mark_success()
            return result

        should_fallback = (
            self._request_count == 1
            and self._pansc_from_db
            and not self._had_success
            and bool(self.api.pansc)
            and self.db is not None
        )
        if not should_fallback:
            return result

        errno = result.get('errno', -1)
        error_msg = result.get('show_msg') or result.get('errmsg') or '未知错误'
        print(f"[!] 首次查询失败 (errno={errno}): {error_msg}")
        print("[*] 判定为数据库 PANPSC 可能失效：删除该 PANPSC 并尝试模拟登录重新获取...")

        self._delete_pansc_from_db()
        self._pansc_from_db = False  # 避免重复触发

        try:
            # 清空旧 PANPSC，避免误用
            self.api.client.update_pansc('')
        except Exception:
            pass

        if not self._refresh_pansc_by_login():
            return result

        retry = self.api.query_contacts(phones)
        if retry.get('errno') == 0:
            print("[+] 使用新 PANPSC 重试成功")
            self._mark_success()
        else:
            retry_errno = retry.get('errno', -1)
            retry_msg = retry.get('show_msg') or retry.get('errmsg') or '未知错误'
            print(f"[-] 使用新 PANPSC 重试仍失败 (errno={retry_errno}): {retry_msg}")
        return retry

    def query_vcf(self, vcf_path: str, output_file: str = None, start_batch: int = 1):
        """
        查询 VCF 文件中的所有手机号

        Args:
            vcf_path: VCF 文件路径
            output_file: 输出文件路径（可选）
            start_batch: 从第几批开始查询（默认1）

        Returns:
            ResultSaver 结果保存器
        """
        # 检查 PANPSC
        if not self.api.pansc:
            print("[-] 错误: 没有 PANPSC，无法进行查询")
            print("    请在 baidu_config.py 中配置 PANPSC，或启用登录模式获取")
            return None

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
        self.saver = ResultSaver(output_file or "baidu_query_results.txt")

        # 多线程模式（仅并发请求；结果仍按批次顺序写入，保持断点语义）
        if self.threads > 1:
            return self._query_vcf_multithread(vcf_path, output_file, start_batch)

        # 逐批查询（单线程）
        total_users = 0
        total_not_found = 0

        # 使用切片从指定批次开始
        batches_to_process = batches[start_batch - 1:]
        completed_batches = start_batch - 1

        # 标记是否成功完成所有批次
        all_completed = False

        if TQDM_AVAILABLE:
            iterator = tqdm(enumerate(batches_to_process, start=start_batch),
                           desc="查询进度", unit="批",
                           total=total_batches,
                           initial=start_batch - 1,
                           bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]')
            for batch_idx, batch in iterator:
                phone_list = list(batch.keys())

                try:
                    result = self._query_contacts_with_db_pansc_fallback(batch)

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

                        # 保存到数据库
                        if self.db and records:
                            new_count = self.db.insert_users_batch(records)
                            self.db.log_query("vcf", vcf_path, len(records), True)

                        # 查询成功，保存 PANPSC
                        self._save_pansc_if_success()

                        self.saver.add(result, phone_list)

                        # 保存进度（下一批次）
                        save_progress(vcf_path, output_file or "", batch_idx + 1, total_batches, "")

                    else:
                        # 查询失败，中断并保存进度
                        error_msg = result.get('show_msg', '未知错误')
                        errno = result.get('errno', -1)
                        print(f"\n[-] 批次 {batch_idx} 查询失败 (errno={errno}): {error_msg}")
                        print(f"[!] 已保存进度到批次 {batch_idx}，使用 --resume 继续")

                        if self.db:
                            self.db.log_query("vcf", vcf_path, 0, False, error_msg)

                        self.saver.add(result, phone_list)

                        # 保存进度（当前批次未完成）
                        save_progress(vcf_path, output_file or "", batch_idx, total_batches, error_msg)

                        # 中断执行
                        break

                except Exception as e:
                    print(f"\n[-] 批次 {batch_idx} 异常: {e}")
                    save_progress(vcf_path, output_file or "", batch_idx, total_batches, str(e))
                    break
            else:
                # 循环正常完成（没有被 break）
                all_completed = True
        else:
            for batch_idx, batch in enumerate(batches_to_process, start=start_batch):
                phone_list = list(batch.keys())
                print(f"\n[*] 批次 {batch_idx}/{total_batches}: {len(phone_list)} 个手机号")

                try:
                    result = self._query_contacts_with_db_pansc_fallback(batch)

                    if result.get('errno') == 0:
                        records = result.get('records', [])
                        print(f"    [+] 找到 {len(records)} 个用户")

                        if self.db and records:
                            new_count = self.db.insert_users_batch(records)
                            self.db.log_query("vcf", vcf_path, len(records), True)

                        # 查询成功，保存 PANPSC
                        self._save_pansc_if_success()

                        self.saver.add(result, phone_list)
                        save_progress(vcf_path, output_file or "", batch_idx + 1, total_batches, "")

                    else:
                        # 查询失败，中断并保存进度
                        error_msg = result.get('show_msg', '未知错误')
                        errno = result.get('errno', -1)
                        print(f"    [-] 查询失败 (errno={errno}): {error_msg}")
                        print(f"[!] 已保存进度到批次 {batch_idx}，使用 --resume 继续")

                        if self.db:
                            self.db.log_query("vcf", vcf_path, 0, False, error_msg)

                        self.saver.add(result, phone_list)
                        save_progress(vcf_path, output_file or "", batch_idx, total_batches, error_msg)

                        # 中断执行
                        break

                except Exception as e:
                    print(f"    [-] 异常: {e}")
                    save_progress(vcf_path, output_file or "", batch_idx, total_batches, str(e))
                    break
            else:
                # 循环正常完成（没有被 break）
                all_completed = True

        # 保存结果
        self.saver.save()

        # 成功完成所有批次时清除进度文件
        if all_completed:
            clear_progress()

        return self.saver

    def _query_vcf_multithread(self, vcf_path: str, output_file: str = None, start_batch: int = 1):
        from .threaded_batches import iter_ordered_batch_results

        # 检查 PANPSC
        if not self.api.pansc:
            print("[-] 错误: 没有 PANPSC，无法进行查询")
            print("    请在 baidu_config.py 中配置 PANPSC，或启用登录模式获取")
            return None

        print(f"\n[*] 读取 VCF 文件: {vcf_path}")
        phones = VCFReader.read(vcf_path)
        print(f"[+] 读取到 {len(phones)} 个手机号")
        if not phones:
            print("[-] 没有找到手机号")
            return None

        batches = VCFReader.batch_split(phones, self.batch_size)
        total_batches = len(batches)
        print(f"[*] 分成 {total_batches} 批，每批最多 {self.batch_size} 个")

        if start_batch > total_batches:
            print(f"[-] 起始批次 {start_batch} 超过总批次数 {total_batches}")
            return None

        if start_batch > 1:
            print(f"[*] 从第 {start_batch} 批开始查询")

        self.saver = ResultSaver(output_file or "baidu_query_results.txt")

        total_users = 0
        total_not_found = 0

        # 先同步执行首个批次（用于触发“数据库 PANPSC 首次失败回退登录”的策略）
        first_batch = batches[start_batch - 1]
        first_phone_list = list(first_batch.keys())
        first_result = self._query_contacts_with_db_pansc_fallback(first_batch)

        if first_result.get("errno") == 0:
            records = first_result.get("records", [])
            found_phones = {r.get("input", "") for r in records}
            total_users += len(records)
            total_not_found += (len(first_phone_list) - len(found_phones))

            if self.db and records:
                self.db.insert_users_batch(records)
                self.db.log_query("vcf", vcf_path, len(records), True)

            self._save_pansc_if_success()
            self.saver.add(first_result, first_phone_list)
            save_progress(vcf_path, output_file or "", start_batch + 1, total_batches, "")
        else:
            error_msg = first_result.get("show_msg", "未知错误")
            errno = first_result.get("errno", -1)
            print(f"\n[-] 批次 {start_batch} 查询失败 (errno={errno}): {error_msg}")
            print(f"[!] 已保存进度到批次 {start_batch}，使用 --resume 继续")
            if self.db:
                self.db.log_query("vcf", vcf_path, 0, False, error_msg)
            self.saver.add(first_result, first_phone_list)
            save_progress(vcf_path, output_file or "", start_batch, total_batches, error_msg)
            self.saver.save()
            return self.saver

        # 剩余批次并发请求，但按批次顺序提交写入
        start_next = start_batch + 1
        all_completed = (start_next > total_batches)

        if TQDM_AVAILABLE:
            iterator = tqdm(
                total=total_batches,
                initial=start_batch,
                desc="查询进度",
                unit="批",
                bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]',
            )
        else:
            iterator = None

        def _fetch(batch: Dict[str, str]) -> Dict:
            return self.api.query_contacts(batch)

        if start_next <= total_batches:
            for br in iter_ordered_batch_results(
                batches=batches,
                start_batch=start_next,
                fetch=_fetch,
                max_workers=self.threads,
            ):
                batch_idx = br.batch_idx
                phone_list = br.phone_list
                result = br.result

                if result.get("errno") == 0:
                    records = result.get("records", [])
                    found_phones = {r.get("input", "") for r in records}

                    total_users += len(records)
                    total_not_found += (len(phone_list) - len(found_phones))

                    if iterator is not None:
                        iterator.update(1)
                        iterator.set_postfix_str(f"找到:{total_users} 未找到:{total_not_found}")

                    if self.db and records:
                        self.db.insert_users_batch(records)
                        self.db.log_query("vcf", vcf_path, len(records), True)

                    self._save_pansc_if_success()
                    self.saver.add(result, phone_list)
                    save_progress(vcf_path, output_file or "", batch_idx + 1, total_batches, "")
                else:
                    error_msg = result.get("show_msg", "未知错误")
                    errno = result.get("errno", -1)
                    print(f"\n[-] 批次 {batch_idx} 查询失败 (errno={errno}): {error_msg}")
                    print(f"[!] 已保存进度到批次 {batch_idx}，使用 --resume 继续")

                    if self.db:
                        self.db.log_query("vcf", vcf_path, 0, False, error_msg)

                    self.saver.add(result, phone_list)
                    save_progress(vcf_path, output_file or "", batch_idx, total_batches, error_msg)
                    all_completed = False
                    break
            else:
                all_completed = True

        if iterator is not None:
            iterator.close()

        self.saver.save()
        if all_completed:
            clear_progress()
        return self.saver

    def query_phones(self, phones: Dict[str, str], output_file: str = None):
        """
        查询手机号列表

        Args:
            phones: {phone: name} 字典
            output_file: 输出文件路径

        Returns:
            ResultSaver 结果保存器
        """
        # 检查 PANPSC
        if not self.api.pansc:
            print("[-] 错误: 没有 PANPSC，无法进行查询")
            print("    请在 baidu_config.py 中配置 PANPSC，或启用登录模式获取")
            return None

        self.saver = ResultSaver(output_file or "baidu_query_results.txt")

        # 分批
        batches = VCFReader.batch_split(phones, self.batch_size)
        total_batches = len(batches)

        print(f"[*] 查询 {len(phones)} 个手机号，分 {total_batches} 批")

        total_users = 0
        total_not_found = 0

        for batch_idx, batch in enumerate(batches, start=1):
            phone_list = list(batch.keys())
            print(f"[*] 批次 {batch_idx}/{total_batches}: {len(phone_list)} 个")

            try:
                result = self._query_contacts_with_db_pansc_fallback(batch)

                if result.get('errno') == 0:
                    records = result.get('records', [])
                    found_phones = set()
                    for r in records:
                        found_phones.add(r.get('input', ''))

                    found_count = len(records)
                    not_found_count = len(phone_list) - len(found_phones)

                    total_users += found_count
                    total_not_found += not_found_count

                    print(f"    [+] 找到 {found_count} 个用户")

                    if self.db and records:
                        self.db.insert_users_batch(records)
                        self.db.log_query("batch", str(len(phone_list)), len(records), True)

                    # 查询成功，保存 PANPSC
                    self._save_pansc_if_success()

                    self.saver.add(result, phone_list)

                else:
                    # 查询失败，中断执行
                    error_msg = result.get('show_msg', '未知错误')
                    errno = result.get('errno', -1)
                    print(f"    [-] 查询失败 (errno={errno}): {error_msg}")
                    print(f"[!] 查询中断，进度已保存")

                    if getattr(self.api, "debug", False):
                        try:
                            from api.helpers import validate_bduss
                            v = validate_bduss(self.api.bduss, self.api.stoken)
                            print(
                                f"[DEBUG] BDUSS 状态: valid={v.get('valid')} errno={v.get('errno')} msg={v.get('message')}"
                            )
                        except Exception as e:
                            print(f"[DEBUG] BDUSS 状态检查失败: {e}")

                    if self.db:
                        self.db.log_query("batch", str(len(phone_list)), 0, False, error_msg)

                    self.saver.add(result, phone_list)
                    break

                # 请求间隔
                if batch_idx < total_batches:
                    time.sleep(REQUEST_DELAY)

            except Exception as e:
                print(f"    [-] 异常: {e}")
                break

        self.saver.save()
        return self.saver

    def search_user(self, keyword: str) -> Optional[Dict]:
        """
        搜索用户

        Args:
            keyword: 搜索关键词

        Returns:
            查询结果
        """
        # 检查 PANPSC
        if not self.api.pansc:
            print("[-] 错误: 没有 PANPSC，无法进行查询")
            print("    请在 baidu_config.py 中配置 PANPSC，或启用登录模式获取")
            return None

        print(f"[*] 搜索用户: {keyword}")

        try:
            result = self.api.search_user(keyword)

            if result.get('errno') == 0:
                records = result.get('records', [])
                print(f"[+] 成功! 找到 {len(records)} 个用户")

                # 保存到数据库
                if self.db and records:
                    new_count = self.db.insert_users_batch(records)
                    print(f"[+] 数据库: 新增 {new_count} 条，更新 {len(records) - new_count} 条")
                    self.db.log_query("search", keyword, len(records), True)

                # 查询成功，保存 PANPSC
                self._save_pansc_if_success()

                # 显示结果
                for i, r in enumerate(records, 1):
                    print(f"\n[{i}]")
                    print(f"  用户名: {r.get('username', 'N/A')}")
                    print(f"  UK: {r.get('uk', 'N/A')}")
                    print(f"  头像: {r.get('avatar_url', 'N/A')}")
            else:
                error_msg = result.get('show_msg', '未知错误')
                errno = result.get('errno', -1)
                print(f"[-] 搜索失败 (errno={errno}): {error_msg}")
                if self.db:
                    self.db.log_query("search", keyword, 0, False, error_msg)

            return result

        except Exception as e:
            print(f"[-] 搜索异常: {e}")
            return None

    def close(self):
        """关闭数据库连接"""
        if self.db:
            self.db.close()
