# -*- coding: utf-8 -*-
"""
账号管理模块

负责从文件中读取账号配置，支持多种格式
"""

import os
import re
from typing import Optional, List, Tuple
from dataclasses import dataclass


@dataclass
class Account:
    """账号信息"""
    account: str      # 账号
    password: str     # 密码
    bduss: str        # 百度 BDUSS
    stoken: str       # 百度 STOKEN
    ptoken: str = ""  # 百度 PTOKEN（可选，用于 webLogin）
    cuid: str = ""    # 百度 CUID/BAIDUID（用于设备指纹）

    def __str__(self):
        return f"{self.account}"


class AccountManager:
    """账号管理器"""

    def __init__(self, file_path: str):
        """
        初始化账号管理器

        Args:
            file_path: 账号文件路径
        """
        self.file_path = file_path

    def _split_line(self, line: str) -> Optional[List[str]]:
        """
        按分隔符拆分单行数据，兼容 '----' 与 '---' 两种格式

        Returns:
            parts 列表，失败返回 None
        """
        delimiter = None
        if "----" in line:
            delimiter = "----"
        elif "---" in line:
            delimiter = "---"

        if not delimiter:
            return None

        return [p.strip() for p in line.split(delimiter)]

    def _extract_cookie_value(self, cookie: str, key: str) -> Optional[str]:
        """
        从 Cookie 字符串中提取指定 key 的值（如 BDUSS / STOKEN）
        """
        pattern = rf"(?:^|[;\s]){re.escape(key)}=([^;\s]+)"
        m = re.search(pattern, cookie)
        return m.group(1).strip() if m else None

    def load(self, line_num: int) -> Optional[Account]:
        """
        加载指定行的账号

        Args:
            line_num: 行号（从1开始）

        Returns:
            Account 对象，失败返回 None
        """
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            if line_num < 1 or line_num > len(lines):
                print(f"[-] 行号 {line_num} 超出范围（文件共 {len(lines)} 行）")
                return None

            line = lines[line_num - 1].strip()
            return self._parse_line(line, line_num)

        except FileNotFoundError:
            print(f"[-] 文件不存在: {self.file_path}")
            return None
        except Exception as e:
            print(f"[-] 读取文件失败: {e}")
            return None

    def load_all(self) -> List[Account]:
        """
        加载所有账号

        Returns:
            Account 对象列表
        """
        accounts = []
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    account = self._parse_line(line, line_num)
                    if account:
                        accounts.append(account)
        except Exception as e:
            print(f"[-] 读取文件失败: {e}")
        return accounts

    def list_accounts(self) -> List[Tuple[int, str]]:
        """
        列出所有账号

        Returns:
            (行号, 账号) 列表
        """
        result = []
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    account = self._parse_account_from_line(line)
                    if account:
                        result.append((line_num, account))
                    else:
                        result.append((line_num, "(格式错误)"))
        except FileNotFoundError:
            print(f"[-] 文件不存在: {self.file_path}")
        except Exception as e:
            print(f"[-] 读取文件失败: {e}")
        return result

    def count(self) -> int:
        """获取账号总数"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return sum(1 for line in f if line.strip())
        except:
            return 0

    def _parse_line(self, line: str, line_num: int = 0) -> Optional[Account]:
        """
        解析单行数据

        Args:
            line: 行内容
            line_num: 行号（用于错误提示）

        Returns:
            Account 对象，失败返回 None
        """
        parts = self._split_line(line)
        if not parts:
            if line_num > 0:
                print(f"[-] 第 {line_num} 行格式错误（缺少分隔符 '----' 或 '---'）")
            return None

        # 支持两种格式：
        # 1) account----password----BDUSS----STOKEN
        # 2) account----password----<Cookie...>   (Cookie 中包含 BDUSS=...; STOKEN=...; PTOKEN=...;)
        if len(parts) < 3:
            if line_num > 0:
                print(f"[-] 第 {line_num} 行格式错误（需要至少3个字段，实际{len(parts)}个）")
            return None

        account = parts[0].strip()
        password = parts[1].strip()

        bduss = ""
        stoken = ""
        ptoken = ""

        if len(parts) >= 4:
            bduss = parts[2].strip()
            stoken = parts[3].strip()
        else:
            cookie = parts[2].strip()
            bduss = self._extract_cookie_value(cookie, "BDUSS") or ""
            stoken = self._extract_cookie_value(cookie, "STOKEN") or ""
            ptoken = self._extract_cookie_value(cookie, "PTOKEN") or ""
            if not bduss:
                bduss = self._extract_cookie_value(cookie, "BDUSS_BFESS") or ""
            if not stoken:
                stoken = self._extract_cookie_value(cookie, "STOKEN_BFESS") or ""
            if not ptoken:
                ptoken = self._extract_cookie_value(cookie, "PTOKEN_BFESS") or ""

        if not bduss or not stoken:
            if line_num > 0:
                print(f"[-] 第 {line_num} 行 BDUSS 或 STOKEN 为空")
            return None

        # 提取 cuid（从 Cookie 字符串中）
        cuid = ""
        if len(parts) == 3:
            cookie = parts[2].strip()
            cuid = self._extract_cookie_value(cookie, "cuid") or ""
        if cuid:
            print(f"    [+] 从 Cookie 中提取到 cuid: {cuid}")

        if ptoken:
            print(f"    [+] 从 Cookie 中提取到 PTOKEN: {ptoken[:20]}...")

        return Account(
            account=account,
            password=password,
            bduss=bduss,
            stoken=stoken,
            ptoken=ptoken,
            cuid=cuid
        )

    def _parse_account_from_line(self, line: str) -> Optional[str]:
        """从行中提取账号名"""
        parts = self._split_line(line)
        if parts and len(parts) >= 1:
            return parts[0].strip()
        return None


# 便捷函数
def get_account_manager(file_path: str) -> AccountManager:
    """获取账号管理器实例"""
    return AccountManager(file_path)


def load_account(file_path: str, line_num: int) -> Optional[Account]:
    """
    快捷加载单个账号

    Args:
        file_path: 文件路径
        line_num: 行号

    Returns:
        Account 对象，失败返回 None
    """
    manager = AccountManager(file_path)
    return manager.load(line_num)


def list_accounts(file_path: str) -> List[Tuple[int, str]]:
    """
    快捷列出所有账号

    Args:
        file_path: 文件路径

    Returns:
        (行号, 账号) 列表
    """
    manager = AccountManager(file_path)
    return manager.list_accounts()
