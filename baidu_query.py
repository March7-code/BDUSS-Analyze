#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
百度网盘通讯录查询 - 主程序

功能:
1. 从 VCF 文件读取手机号
2. 批量查询（支持分批处理）
3. 保存查询结果到数据库和文件
4. 断点续传支持

命令行参数:
    vcf <文件> [输出文件] [--start N]   - 查询 VCF 文件
    phone <手机号> [输出文件]           - 查询单个手机号
    search <关键词>                     - 搜索用户
    db search <关键词>                   - 数据库搜索
    db export [输出文件]                - 数据库导出
    db show <数量>                      - 显示最近查询

    --no-login                          - 禁用模拟登录（使用手动 Cookie）
    --method M                          - 获取 PANPSC 的方式：1/2/3/all（默认 1；兼容 4=3）
    --use-config                        - 强制使用 baidu_config.py 中的 BDUSS/STOKEN/PANPSC（不读账号文件、不从数据库加载 PANPSC）
    --debug                             - 显示调试信息
"""

import os
import sys
from typing import Optional

from baidu_config import *
from api import (
    BaiduContactsAPI,
    ContactQuery,
    ProgressManager,
    clear_progress,
    AccountManager,
    load_account,
)
from baidu_db import BaiduUserDatabase


class CommandLineApp:
    """命令行应用"""

    def __init__(self):
        self.api: Optional[BaiduContactsAPI] = None
        self.query: Optional[ContactQuery] = None
        # 保存原始配置
        self._config_bduss = BDUSS
        self._config_stoken = STOKEN
        # 当前使用的账号信息
        self.current_account = None

    def init_api(
        self,
        enable_login: bool = True,
        debug: bool = False,
        threads: int = 1,
        pansc_method: str = '1',
        login_state_method: int = 0,
        fresh_pansc: bool = False,
        use_config_creds: bool = False,
    ):
        """初始化 API"""
        # PANPSC 选择策略：
        # - use_config_creds=True：只使用配置文件中的 PANPSC（不从数据库加载）
        # - 否则：优先配置 PANPSC，缺失则从数据库加载（fresh_pansc=True 时跳过）
        pansc = '' if fresh_pansc else PANPSC
        pansc_from_db = False

        if (not use_config_creds) and (not pansc) and (not fresh_pansc):
            try:
                db = BaiduUserDatabase(DB_FILE)
                saved_pansc = db.get_pansc(BDUSS)
                if saved_pansc:
                    pansc = saved_pansc
                    pansc_from_db = True
                    print(f"[+] 从数据库加载 PANPSC")
                db.close()
            except Exception as e:
                print(f"[-] 从数据库加载 PANPSC 失败: {e}")

        # 如果已经有 PANPSC（来自 config 或 db），默认跳过登录，避免改变应用状态
        actual_enable_login = enable_login
        if pansc_from_db:
            actual_enable_login = False
            print("[*] 使用数据库 PANPSC，跳过登录")
        elif use_config_creds and pansc:
            actual_enable_login = False
            print("[*] 使用配置 PANPSC，跳过登录")

        self.api = BaiduContactsAPI(
            bduss=BDUSS,
            stoken=STOKEN,
            cuid=CUID,
            devuid=DEVUID,
            firstlaunchtime=FIRSTLAUNCHTIME,
            pansc=pansc,
            bdpp_ndid=BDPP_NDID,
            bdpp_gid=BDPP_GID,
            enable_login=actual_enable_login,
            login_method=pansc_method,
            login_state_method=login_state_method,
            debug=debug,
            fixed_timestamp=FIXED_TIMESTAMP if FIXED_TIMESTAMP else None,
            fixed_logid=FIXED_LOGID if FIXED_LOGID else None,
            fixed_user_list=FIXED_USER_LIST if FIXED_USER_LIST else None,
            fixed_rand=FIXED_RAND if FIXED_RAND else None,
        )

        self.query = ContactQuery(
            self.api,
            batch_size=BATCH_SIZE,
            db_path=DB_FILE,
            pansc_from_db=pansc_from_db,
            threads=threads,
        )

    def load_account(
        self,
        line_num: int,
        enable_login: bool = True,
        debug: bool = False,
        threads: int = 1,
        pansc_method: str = '1',
        login_state_method: int = 0,
        fresh_pansc: bool = False,
    ):
        """
        从账号文件加载指定行的配置（覆盖 config 中的配置）

        Args:
            line_num: 行号（从1开始）
            enable_login: 是否启用登录
            debug: 是否调试模式
        """
        manager = AccountManager(ACCOUNT_FILE)
        account_obj = manager.load(line_num)

        if not account_obj:
            print("[-] 加载账号失败")
            return False

        self.current_account = account_obj.account
        print(f"\n[*] 使用账号: {account_obj.account}")

        # Debug 模式输出
        if debug:
            print(f"[DEBUG] 加载的 BDUSS: {account_obj.bduss[:30]}...")
            print(f"[DEBUG] 加载的 STOKEN: {account_obj.stoken[:30]}...")

        # 直接传递参数，覆盖 config 配置
        pansc = '' if fresh_pansc else PANPSC
        pansc_from_db = False

        # 尝试从数据库加载 PANPSC
        if (not pansc) and (not fresh_pansc):
            try:
                db = BaiduUserDatabase(DB_FILE)
                saved_pansc = db.get_pansc(account_obj.bduss)
                if saved_pansc:
                    pansc = saved_pansc
                    pansc_from_db = True
                    print(f"[+] 从数据库加载 PANPSC")
                db.close()
            except Exception as e:
                print(f"[-] 从数据库加载 PANPSC 失败: {e}")

        # 如果从数据库加载到 PANPSC，禁用登录
        actual_enable_login = enable_login
        if pansc_from_db:
            actual_enable_login = False
            print("[*] 使用数据库 PANPSC，跳过登录")

        # 创建 API（使用文件中的配置，进行验证）
        self.api = BaiduContactsAPI(
            bduss=account_obj.bduss,
            stoken=account_obj.stoken,
            cuid=CUID,
            devuid=DEVUID,
            firstlaunchtime=FIRSTLAUNCHTIME,
            pansc=pansc,
            bdpp_ndid=BDPP_NDID,
            bdpp_gid=BDPP_GID,
            enable_login=actual_enable_login,
            login_method=pansc_method,
            login_state_method=login_state_method,
            validate_creds=True,  # 进行验证
            debug=debug,
            fixed_timestamp=FIXED_TIMESTAMP if FIXED_TIMESTAMP else None,
            fixed_logid=FIXED_LOGID if FIXED_LOGID else None,
            fixed_user_list=FIXED_USER_LIST if FIXED_USER_LIST else None,
            fixed_rand=FIXED_RAND if FIXED_RAND else None,
        )

        self.query = ContactQuery(
            self.api,
            batch_size=BATCH_SIZE,
            db_path=DB_FILE,
            pansc_from_db=pansc_from_db,
            threads=threads,
        )
        return True

    def cmd_vcf(self, vcf_path: str, output_file: str = None, start_batch: int = 1):
        """查询 VCF 文件"""
        self.query.query_vcf(vcf_path, output_file, start_batch)

    def cmd_phone(self, phone: str, output_file: str = None):
        """查询单个手机号"""
        self.query.query_phones({phone: phone}, output_file)

    def cmd_search(self, keyword: str):
        """搜索用户"""
        self.query.search_user(keyword)

    def cmd_db_search(self, keyword: str):
        """数据库搜索"""
        db = BaiduUserDatabase(DB_FILE)
        results = db.search_all(keyword)
        db.close()

        if results:
            print(f"\n[*] 找到 {len(results)} 条记录:")
            for r in results:
                print(f"  - {r.get('username', 'N/A')} | {r.get('phone', 'N/A')} | UK: {r.get('uk', 'N/A')}")
        else:
            print("[-] 没有找到匹配记录")

    def cmd_db_export(self, output_file: str = "baidu_export.txt"):
        """数据库导出"""
        db = BaiduUserDatabase(DB_FILE)
        count = db.export_to_txt(output_file)
        db.close()
        print(f"[+] 已导出 {count} 条记录到 {output_file}")

    def cmd_db_show(self, limit: int = 20):
        """显示最近查询"""
        db = BaiduUserDatabase(DB_FILE)
        db.print_stats()
        db.close()

    def cmd_clear_progress(self):
        """清除查询进度"""
        clear_progress()


def print_banner():
    """打印横幅"""
    print("=" * 60)
    print("百度网盘通讯录查询工具")
    print("=" * 60)


def print_help():
    """打印帮助"""
    print("\n用法:")
    print("  python baidu_query.py vcf <文件> [输出] [--start N] [--resume]")
    print("  python baidu_query.py phone <手机号> [输出]")
    print("  python baidu_query.py search <关键词>")
    print("  python baidu_query.py db search <关键词>")
    print("  python baidu_query.py db export [文件]")
    print("  python baidu_query.py db show [数量]")
    print("\n断点续传:")
    print("  - 若检测到已保存进度，且未指定 --start，则默认自动继续（等同于 --resume）")
    print("\n账号管理:")
    print("  --list-accounts [N]      列出所有可用账号（可选：显示第 N 行的 BDUSS/STOKEN）")
    print("  --account N              使用第 N 行的账号配置")
    print("\n选项:")
    print("  --no-login    禁用模拟登录（使用手动配置的 Cookie）")
    print("  --method M    获取 PANPSC 的方式：1/2/3/all（默认 1；兼容 4=3）")
    print("  --login-method N  登录态设置方式：0/1/2/3/4（默认 0，自动尝试）")
    print("  --fresh-pansc     忽略配置/数据库 PANPSC，强制本次重新获取并直接用于查询")
    print("  --use-config      强制使用 baidu_config.py 中的 BDUSS/STOKEN/PANPSC（不读账号文件、不从数据库加载 PANPSC）")
    print("  --debug       显示调试信息")
    print("  --threads N   并发线程数（默认 1；>1 将并发请求不同批次）")
    print("  --start N     从第 N 批开始查询")
    print("  --resume      继续上次未完成的查询")
    print("  --clear       清除查询进度")


def main():
    """主函数"""
    print_banner()

    # 解析参数
    debug_mode = "--debug" in sys.argv
    no_login_mode = "--no-login" in sys.argv
    fresh_pansc = "--fresh-pansc" in sys.argv
    use_config_creds = "--use-config" in sys.argv
    account_line = None
    threads = 1
    pansc_method = '1'
    login_state_method = 0

    # 提取 --account 参数
    for i, arg in enumerate(sys.argv):
        if arg == "--account" and i + 1 < len(sys.argv):
            try:
                account_line = int(sys.argv[i + 1])
            except ValueError:
                print(f"[-] --account 参数需要数字")
            break

    if use_config_creds and account_line:
        print("[-] --use-config 与 --account 不能同时使用")
        return

    if use_config_creds and no_login_mode and (not PANPSC) and (not fresh_pansc):
        print("[-] 使用 --use-config 时，baidu_config.py 的 PANPSC 为空，且你指定了 --no-login")
        print("    请选择其一：")
        print("    1) 在 baidu_config.py 填写 PANPSC 后再运行 --use-config --no-login")
        print("    2) 去掉 --no-login，并加 --fresh-pansc 让程序本次重新获取 PANPSC")
        return

    # 提取 --threads 参数
    for i, arg in enumerate(sys.argv):
        if arg == "--threads" and i + 1 < len(sys.argv):
            try:
                threads = int(sys.argv[i + 1])
            except ValueError:
                print("[-] --threads 参数需要数字")
                return
            if threads < 1:
                print("[-] --threads 必须 >= 1")
                return
            break

    # 提取 --method 参数（用于模拟登录获取 PANPSC）
    for i, arg in enumerate(sys.argv):
        if arg == "--method" and i + 1 < len(sys.argv):
            pansc_method = sys.argv[i + 1]
            if pansc_method == "4":
                pansc_method = "3"
            break

    # 提取 --login-method 参数（用于选择“设置登录态”的方式）
    for i, arg in enumerate(sys.argv):
        if arg == "--login-method" and i + 1 < len(sys.argv):
            try:
                login_state_method = int(sys.argv[i + 1])
            except ValueError:
                print("[-] --login-method 参数需要数字")
                return
            break

    # 不需要登录的命令
    if len(sys.argv) >= 2:
        cmd = sys.argv[1]

        if cmd in ("--help", "-h", "--clear"):
            if cmd == "--clear":
                clear_progress()
            else:
                print_help()
            return

        # 列出账号
        if cmd == "--list-accounts":
            manager = AccountManager(ACCOUNT_FILE)

            # 允许：python baidu_query.py --list-accounts N
            line_num = None
            if len(sys.argv) >= 3 and not sys.argv[2].startswith("-"):
                try:
                    line_num = int(sys.argv[2])
                except ValueError:
                    line_num = None

            if line_num:
                account_obj = manager.load(line_num)
                if not account_obj:
                    return

                def _mask(value: str, keep: int = 12) -> str:
                    if not value:
                        return ""
                    if len(value) <= keep:
                        return value
                    return value[:keep] + "..."

                print(f"\n[*] 账号文件: {ACCOUNT_FILE}")
                print(f"[*] 第 {line_num} 行账号: {account_obj.account}")
                print(f"[*] BDUSS: {_mask(account_obj.bduss)}")
                print(f"[*] STOKEN: {_mask(account_obj.stoken)}")
            else:
                accounts = manager.list_accounts()
                print(f"\n[*] 账号文件: {ACCOUNT_FILE}")
                print(f"[*] 共 {len(accounts)} 个账号\n")
                for line_num, account in accounts:
                    print(f"  [{line_num}] {account}")
            return

    # 检查断点续传
    ProgressManager.print_resume_info()

    # 初始化应用
    app = CommandLineApp()

    # 如果指定了账号行，从文件加载
    if account_line:
        if not app.load_account(
            account_line,
            enable_login=not no_login_mode,
            debug=debug_mode,
            threads=threads,
            pansc_method=pansc_method,
            login_state_method=login_state_method,
            fresh_pansc=fresh_pansc,
        ):
            return
    else:
        # 使用默认配置
        try:
            app.init_api(
                enable_login=not no_login_mode,
                debug=debug_mode,
                threads=threads,
                pansc_method=pansc_method,
                login_state_method=login_state_method,
                fresh_pansc=fresh_pansc,
                use_config_creds=use_config_creds,
            )
        except ValueError as e:
            print(f"\n[-] {e}")
            print("\n提示: 请检查 baidu_config.py 中的配置，或使用 --account N 参数")
            return

    # 处理命令
    if len(sys.argv) < 2:
        print_help()
        return

    cmd = sys.argv[1]

    # 处理子命令
    if cmd == "vcf" and len(sys.argv) > 2:
        vcf_path = sys.argv[2]
        output_file = None
        start_batch = 1
        use_resume = False
        start_specified = False
        i = 3

        while i < len(sys.argv):
            arg = sys.argv[i]
            if arg == "--resume":
                use_resume = True
                i += 1
            elif arg == "--start" and i + 1 < len(sys.argv):
                start_specified = True
                try:
                    start_batch = int(sys.argv[i + 1])
                except ValueError:
                    print("[-] --start 参数需要数字")
                    return
                i += 2
            elif arg == "--account":
                # 跳过 --account 及其值
                i += 2
            elif arg == "--method":
                # 跳过 --method 及其值（全局参数）
                i += 2
            elif arg == "--login-method":
                # 跳过 --login-method 及其值（全局参数）
                i += 2
            elif arg == "--threads":
                # 跳过 --threads 及其值（全局参数）
                i += 2
            elif not arg.startswith("--"):
                output_file = arg
                i += 1
            else:
                i += 1

        # 断点续传：
        # 1) 显式 --resume：强制使用保存的进度
        # 2) 未指定 --start 且存在保存进度：默认自动继续（避免误从第1批重跑）
        if (not use_resume) and (not start_specified):
            resume_batch, resume_vcf, resume_output, resume_error, resume_total = ProgressManager.load()
            if resume_batch and ProgressManager.check_vcf_match(vcf_path, resume_vcf):
                use_resume = True
                print("[*] 检测到已保存进度，自动继续（等同于 --resume）")

        # --resume 优先级最高：无论参数顺序如何，都以保存的进度为准
        if use_resume:
            resume_batch, resume_vcf, resume_output, resume_error, resume_total = ProgressManager.load()
            if resume_batch:
                # 检查 VCF 文件是否匹配
                if not ProgressManager.check_vcf_match(vcf_path, resume_vcf):
                    print(f"\n[!] 警告: VCF 文件不匹配!")
                    print(f"    进度文件: {os.path.basename(resume_vcf)}")
                    print(f"    当前文件: {os.path.basename(vcf_path)}")
                    print("[!] 使用 --start 参数手动指定批次，或指定正确的 VCF 文件")
                    return
                start_batch = int(resume_batch)
                if not output_file and resume_output:
                    output_file = resume_output
                print(f"[*] 从批次 {start_batch}/{resume_total} 恢复查询")
            else:
                print("[-] 没有找到保存的进度")
                return

        app.cmd_vcf(vcf_path, output_file, start_batch)

    elif cmd == "phone" and len(sys.argv) > 2:
        phone = sys.argv[2]
        output_file = None
        # 兼容全局参数放在 phone 后面：取第一个非 -- 开头的参数作为输出文件
        i = 3
        while i < len(sys.argv):
            arg = sys.argv[i]
            if arg in ("--account", "--threads", "--method", "--login-method") and i + 1 < len(sys.argv):
                i += 2
                continue
            if not arg.startswith("--"):
                output_file = arg
                break
            i += 1
        app.cmd_phone(phone, output_file)

    elif cmd == "search" and len(sys.argv) > 2:
        keyword = sys.argv[2]
        app.cmd_search(keyword)

    elif cmd == "db" and len(sys.argv) > 2:
        sub_cmd = sys.argv[2]

        if sub_cmd == "search" and len(sys.argv) > 3:
            keyword = sys.argv[3]
            app.cmd_db_search(keyword)

        elif sub_cmd == "export":
            output_file = sys.argv[3] if len(sys.argv) > 3 else None
            app.cmd_db_export(output_file or "baidu_export.txt")

        elif sub_cmd == "show":
            limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20
            app.cmd_db_show(limit)

        else:
            print(f"[-] 未知的 db 子命令: {sub_cmd}")

    else:
        print(f"[-] 未知命令: {cmd}")
        print_help()


if __name__ == "__main__":
    main()
