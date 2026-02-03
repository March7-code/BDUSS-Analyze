# -*- coding: utf-8 -*-
"""
百度网盘 API - 登录认证模块
"""

import json
import re
import time
import requests
from typing import Optional, Dict

from .base import BaiduAPIClient
from .config import RequestConfig
from .frida_rpc import FRIDA_AVAILABLE
from .helpers import validate_bduss
from .helpers import fetch_self_userinfo_from_aiotieba


class LoginResult:
    """登录结果"""
    def __init__(self, success: bool, pansc: str = '', message: str = '',
                 uid: str = '', username: str = ''):
        self.success = success
        self.pansc = pansc
        self.message = message
        self.uid = uid
        self.username = username

    def to_dict(self) -> Dict:
        return {
            'success': self.success,
            'pansc': self.pansc,
            'message': self.message,
            'uid': self.uid,
            'username': self.username,
        }


class Authenticator:
    """认证管理器"""

    def __init__(self, client: BaiduAPIClient, config: RequestConfig):
        """
        初始化认证器

        Args:
            client: BaiduAPIClient 实例
            config: RequestConfig 实例
        """
        self.client = client
        self.config = config

    def validate_credentials(self) -> Dict:
        """
        验证 BDUSS/STOKEN 有效性

        Returns:
            验证结果字典
        """
        print("[*] 验证 BDUSS/STOKEN 有效性...")
        result = validate_bduss(self.client.bduss, self.client.stoken)
        if not result['valid']:
            print(f"[-] {result['message']}")
            print("[!] 请检查 baidu_config.py 中的 BDUSS 和 STOKEN 配置")
            if result['errno'] == -6:
                print("[!] 错误: BDUSS 无效或已过期")
                if FRIDA_AVAILABLE:
                    print("[!] 提示: 你可以调用 extract_credentials_from_app() 从应用中提取有效凭据")
        else:
            print(f"[+] {result['message']}")
        return result

    def login(self, wait_time: int = 10, method: str = '1', login_method: int = 0) -> LoginResult:
        """
        执行完整登录流程

        Returns:
            LoginResult 对象
        """
        print("[*] 正在模拟正常登录流程...")

        # 1. 获取 uid + user_name（必须来自 aiotieba）
        user_name = ""
        if not self.client.uid:
            info = fetch_self_userinfo_from_aiotieba(self.client.bduss)
            if info:
                self.client.update_uid(info["uid"])
                user_name = info["user_name"]
            else:
                return LoginResult(success=False, message="无法通过 aiotieba 获取 uid/user_name")
        else:
            info = fetch_self_userinfo_from_aiotieba(self.client.bduss)
            if info:
                user_name = info.get("user_name", "")

        # 2. 设置应用登录状态（通过 Frida）
        if self.config.use_frida and self.config.rand_generator:
            result = self._login_via_frida(
                wait_time=wait_time,
                method=method,
                login_method=login_method,
                user_name=user_name,
            )
            if result.pansc:
                self.client.update_pansc(result.pansc)

        # 3. 如果还是没有 PANPSC，提示用户
        if not self.client.pansc:
            print("[-] 未能获取到 PANPSC，某些查询可能失败")
            print("    提示: 请在 baidu_config.py 中手动配置 PANPSC")

        print("[+] 登录流程完成")
        return LoginResult(
            success=True,
            pansc=self.client.pansc or '',
            message='登录流程完成',
            uid=self.client.uid or '',
        )

    def _login_via_frida(self, wait_time: int = 10, method: str = '1', login_method: int = 0, user_name: str = "") -> LoginResult:
        """通过 Frida 在应用中设置登录状态"""
        print("[*] 在应用中设置登录状态...")
        print("    [*] 步骤1: 创建 SapiAccount 对象")
        print("    [*] 步骤2: 调用 SapiContext.setCurrentAccount()")
        print("    [*] 步骤3: 创建 AuthBean 并调用 AccountUtils.m711_()")

        # 获取 PTOKEN：优先使用客户端的 PTOKEN，其次从配置读取
        ptoken = self.client.ptoken
        if ptoken:
            print(f"    [+] 使用客户端的 PTOKEN: {ptoken[:20]}...")
        else:
            try:
                from baidu_config import PTOKEN
                ptoken = PTOKEN
                print(f"    [+] 使用配置中的 PTOKEN: {ptoken[:20]}...")
            except ImportError:
                print(f"    [*] 未配置 PTOKEN，将使用 STOKEN 作为替代")
                ptoken = None

        # 获取 UID
        uid = self.client.uid
        if not uid:
            uid = self._get_uid_via_aiotieba()
            if uid:
                self.client.update_uid(uid)
            else:
                return LoginResult(success=False, message='无法获取 uid')

        # 调用完整登录流程
        # do_full_login_and_get_pansc 返回 PANPSC 字符串或 None
        pansc = self.config.rand_generator.do_full_login_and_get_pansc(
            self.client.bduss,
            self.client.stoken,
            uid,
            wait_time=wait_time,
            method=method,
            ptoken=ptoken,
            login_method=login_method,
            user_name=user_name,
        )

        # 验证登录状态
        account_info = self.config.rand_generator.get_account_info()

        if account_info and account_info.get('isLogin'):
            print(f"    [+] 登录成功！isLogin={account_info.get('isLogin')}")
            uid_result = account_info.get('uid', '')
            if uid_result:
                print(f"    [*] UID: {uid_result}")

            # 检查 PANPSC
            if pansc:
                print(f"    [+] 获取到 PANPSC: {pansc[:30]}...")
                self.client.update_pansc(pansc)
                return LoginResult(
                    success=True,
                    pansc=pansc,
                    uid=uid_result,
                )
            else:
                print("    [-] 未获取到 PANPSC")
                return LoginResult(
                    success=True,
                    pansc='',
                    uid=uid_result,
                    message='登录成功但未获取到 PANPSC'
                )
        else:
            print(f"    [-] 登录状态验证失败")
            return LoginResult(success=False, message='登录状态验证失败')

    def _get_uid_via_aiotieba(self) -> Optional[str]:
        """获取 uid：通过 aiotieba"""
        print("[*] 获取 uid...")
        try:
            import asyncio
            import aiotieba as tb

            async def get_uid():
                async with tb.Client(self.client.bduss) as client:
                    info = await client.get_self_info(tb.ReqUInfo.ALL)
                    return str(info.user_id)

            try:
                uid = asyncio.run(get_uid())
            except RuntimeError:
                loop = asyncio.new_event_loop()
                try:
                    uid = loop.run_until_complete(get_uid())
                finally:
                    loop.close()

            if uid:
                print(f"    [+] 获取到 uid: {uid}")
                return uid
        except Exception as e:
            print(f"    [-] aiotieba 获取 uid 失败: {e}")

        print("    [-] 获取 uid 失败")
        return None

    def refresh_pansc(self, wait_time: int = 8) -> Optional[str]:
        """
        刷新 PANPSC

        当 PANPSC 过期或失效时，调用此方法刷新。

        Args:
            wait_time: 等待异步操作完成的秒数（默认8秒）

        Returns:
            新的 PANPSC 字符串，失败返回 None
        """
        if not self.config.use_frida or not self.config.rand_generator:
            print("[-] Frida 未启用，无法刷新 PANPSC")
            return None

        print("[*] 开始刷新 PANPSC...")
        print("    [*] 将触发多种API请求来获取新的 PANPSC")

        pansc = self.config.rand_generator.refresh_pansc(wait_time)

        if pansc:
            self.client.update_pansc(pansc)
            print(f"[+] PANPSC 已更新")

            # 保存到数据库
            try:
                from baidu_db import BaiduUserDatabase
                db = BaiduUserDatabase(self.config.db_path if hasattr(self.config, 'db_path') else 'baidu_users.db')
                db.save_pansc(self.client.bduss, pansc)
                db.close()
                print("[+] PANPSC 已保存到数据库")
            except Exception as e:
                print(f"[-] 保存 PANPSC 到数据库失败: {e}")

        return pansc
