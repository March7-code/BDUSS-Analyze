# -*- coding: utf-8 -*-
"""
百度网盘登录 + PANPSC 获取工具

功能:
1. 使用 Frida 在应用中设置登录状态
2. 触发指定方式获取 PANPSC
3. 支持账号文件管理

使用方法:
    python login_and_get_pansc.py [--account N] [--list-accounts [N]] [--method M]

参数:
    --account N          使用账号文件中第 N 行的账号
    --list-accounts [N]  列出所有账号（或显示第 N 行的详情）
    --method M           指定获取 PANPSC 的方法:
                        1 = Intent ACTION_IS_VIP (推荐，默认)
                        2 = Intent ACTION_GET_EXERCISE_WHEN_PRIVILEGE_CHANGED
                        3 = Intent GET_VIP_OVERDUE_MSG (可能导致登录失效!)
                        all = 使用所有方法

注意: 需要手机已连接USB，并且百度网盘APP正在运行。
"""
import sys
import time

from api import (
    login_and_get_pansc,
    AccountManager,
)
from baidu_config import *


def list_accounts(file_path, line_num=None):
    """
    列出账号

    Args:
        file_path: 账号文件路径
        line_num: 可选，显示第 N 行的详情
    """
    manager = AccountManager(file_path)

    if line_num:
        account_obj = manager.load(line_num)
        if not account_obj:
            return

        def _mask(value, keep=12):
            if not value:
                return ""
            if len(value) <= keep:
                return value
            return value[:keep] + "..."

        print(f"\n[*] 账号文件: {file_path}")
        print(f"[*] 第 {line_num} 行账号: {account_obj.account}")
        print(f"[*] BDUSS: {_mask(account_obj.bduss)}")
        print(f"[*] STOKEN: {_mask(account_obj.stoken)}")
        if account_obj.ptoken:
            print(f"[*] PTOKEN: {_mask(account_obj.ptoken)}")
    else:
        accounts = manager.list_accounts()
        print(f"\n[*] 账号文件: {file_path}")
        print(f"[*] 共 {len(accounts)} 个账号\n")
        for line_num, account in accounts:
            print(f"  [{line_num}] {account}")


def load_account_from_file(file_path, line_num):
    """
    从文件加载账号

    Returns:
        (bduss, stoken, ptoken) 或 None
    """
    manager = AccountManager(file_path)
    account_obj = manager.load(line_num)

    if not account_obj:
        return None

    print(f"\n[*] 使用账号: {account_obj.account}")
    return account_obj.bduss, account_obj.stoken, account_obj.ptoken


def print_method_info(method):
    """打印方法信息"""
    method_names = {
        '1': '方式1: Intent ACTION_IS_VIP (推荐，最安全)',
        'action_vip': '方式1: Intent ACTION_IS_VIP (推荐，最安全)',
        '2': '方式2: Intent ACTION_GET_EXERCISE_WHEN_PRIVILEGE_CHANGED',
        'privilege': '方式2: Intent ACTION_GET_EXERCISE_WHEN_PRIVILEGE_CHANGED',
        '3': '方式3: Intent GET_VIP_OVERDUE_MSG (可能导致登录失效!)',
        'overdue': '方式3: Intent GET_VIP_OVERDUE_MSG (可能导致登录失效!)',
        'all': '使用所有方法',
    }
    print(f"[*] {method_names.get(method, '未知方法')}")


# ==================== 主程序 ====================

def main():
    """主函数"""
    print("=" * 60)
    print("百度网盘登录 + PANPSC 获取工具")
    print("=" * 60)

    # 解析参数
    account_line = None
    list_accounts_line = None
    method = '1'  # 默认使用方法1

    for i, arg in enumerate(sys.argv):
        if arg == "--account" and i + 1 < len(sys.argv):
            try:
                account_line = int(sys.argv[i + 1])
            except ValueError:
                print("[-] --account 参数需要数字")
                return
        elif arg == "--list-accounts":
            if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("-"):
                try:
                    list_accounts_line = int(sys.argv[i + 1])
                except ValueError:
                    pass
        elif arg == "--method" and i + 1 < len(sys.argv):
            method = sys.argv[i + 1]

    # 处理 --list-accounts
    if list_accounts_line is not None:
        list_accounts(ACCOUNT_FILE, list_accounts_line)
        return

    # 获取 BDUSS、STOKEN 和 PTOKEN
    bduss = None
    stoken = None
    ptoken = None

    if account_line:
        # 从账号文件加载
        result = load_account_from_file(ACCOUNT_FILE, account_line)
        if result:
            bduss, stoken, ptoken = result
        else:
            print("[-] 加载账号失败")
            sys.exit(1)
    else:
        # 使用配置文件中的值
        bduss = BDUSS
        stoken = STOKEN
        # 尝试从配置读取 PTOKEN
        try:
            ptoken = PTOKEN
            print(f"    [+] 使用配置中的 PTOKEN: {ptoken[:20]}...")
        except NameError:
            print("    [*] 配置中无 PTOKEN")
        print("[*] 使用 baidu_config.py 中的配置")

    # 打印使用的方法
    print_method_info(method)

    # 执行登录和获取 PANPSC
    print("[*] 开始登录并获取 PANPSC...\n")
    pansc = login_and_get_pansc(bduss, stoken, ptoken=ptoken, wait_time=10, method=method)

    print("\n[*] 执行完成!")
    if pansc:
        print(f"[+] 成功获取 PANPSC: {pansc}")
        print(f"[+] PANPSC 长度: {len(pansc)}")
        print("[*] 可以将其添加到 baidu_config.py 中")
    else:
        print("[-] 未获取到 PANPSC")


if __name__ == "__main__":
    main()
