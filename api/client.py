# -*- coding: utf-8 -*-
"""
百度网盘通讯录 API 客户端 - 主入口

重构后的模块结构:
- base.py: 基础客户端类
- config.py: 请求配置管理
- auth.py: 登录认证逻辑
- contacts.py: 通讯录查询逻辑
- search.py: 用户搜索逻辑
- client.py: 主入口（组合各模块）
"""

from typing import Dict, Optional

from .base import BaiduAPIClient
from .config import RequestConfig
from .auth import Authenticator, LoginResult
from .contacts import ContactsQuery
from .search import UserSearch
from .helpers import validate_bduss


class BaiduContactsAPI:
    """百度网盘通讯录 API - 主入口"""

    def __init__(self, bduss: str, stoken: str, cuid: Optional[str] = None,
                 devuid: Optional[str] = None, firstlaunchtime: Optional[str] = None,
                 pansc: Optional[str] = None, bdpp_ndid: Optional[str] = None,
                 bdpp_gid: Optional[str] = None, uid: Optional[str] = None,
                 use_frida: bool = True, enable_login: bool = True,
                 validate_creds: bool = True, debug: bool = False,
                 fixed_timestamp: Optional[str] = None,
                 fixed_logid: Optional[str] = None,
                 fixed_user_list: Optional[str] = None,
                 fixed_rand: Optional[str] = None,
                 login_method: str = '1',
                 login_wait_time: int = 10,
                 login_state_method: int = 0):
        """
        初始化 API

        Args:
            bduss: 百度 BDUSS (必需)
            stoken: 百度 STOKEN (必需)
            cuid: 设备 CUID (可选)
            devuid: 设备 DEVUID (可选)
            firstlaunchtime: 首次启动时间 (可选)
            pansc: PANPSC Cookie值 (可选)
            bdpp_ndid: BDPP_NDID Cookie值 (可选)
            bdpp_gid: BDPP_GID Cookie值 (可选)
            uid: 用户UID (可选)
            use_frida: 是否使用 Frida RPC 生成 rand (默认 True)
            enable_login: 是否启用模拟登录获取 PANPSC (默认 True)
            validate_creds: 是否验证 BDUSS/STOKEN 有效性 (默认 True)
            debug: 是否打印调试信息 (默认 False)
            fixed_timestamp: 固定时间戳（用于调试）
            fixed_logid: 固定 logid（用于调试）
            fixed_user_list: 固定 user_list（用于调试）
            fixed_rand: 固定 rand（用于调试）
            login_method: 获取 PANPSC 的方式（默认 '1'）
            login_wait_time: 登录等待时间（秒，默认 10）
            login_state_method: 登录态设置方式（0/1/2/3/4，默认 0 自动）
        """
        self.debug = debug
        self.login_method = login_method
        self.login_wait_time = login_wait_time
        self.login_state_method = login_state_method

        # 1. 初始化基础客户端
        self.client = BaiduAPIClient(
            bduss=bduss,
            stoken=stoken,
            cuid=cuid,
            devuid=devuid,
            firstlaunchtime=firstlaunchtime,
            pansc=pansc,
            bdpp_ndid=bdpp_ndid,
            bdpp_gid=bdpp_gid,
            uid=uid,
            debug=debug,
        )

        # 2. 初始化请求配置
        self.config = RequestConfig(
            client=self.client,
            fixed_timestamp=fixed_timestamp,
            fixed_logid=fixed_logid,
            fixed_rand=fixed_rand,
        )

        # 3. 验证凭据
        if validate_creds:
            authenticator = Authenticator(self.client, self.config)
            result = authenticator.validate_credentials()
            if not result['valid']:
                raise ValueError(f"BDUSS 验证失败: {result['errmsg']}")

        # 4. 初始化 Frida
        self.use_frida = False
        if use_frida:
            if self.config.init_frida(for_login=enable_login):
                self.use_frida = True
                print("[+] Frida RPC 已启用")
            else:
                print("[-] Frida 连接失败，将使用备用算法")

        # 5. 登录或获取 uid
        self.enable_login = enable_login
        if enable_login:
            self._do_login()
        else:
            self._ensure_uid()

        # 6. 初始化功能模块
        self.contacts_query = ContactsQuery(
            client=self.client,
            config=self.config,
            fixed_user_list=fixed_user_list,
        )
        self.user_search = UserSearch(
            client=self.client,
            config=self.config,
        )

    def _do_login(self):
        """执行登录流程"""
        print("[*] 登录模式已启用，执行模拟登录流程...")
        authenticator = Authenticator(self.client, self.config)
        result = authenticator.login(
            wait_time=self.login_wait_time,
            method=self.login_method,
            login_method=self.login_state_method,
        )
        if not result.success:
            print(f"[!] 登录失败: {result.message}")

    def _ensure_uid(self):
        """确保有 uid"""
        if not self.client.uid:
            print("[*] 未提供 uid，尝试通过 aiotieba 获取...")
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
                    self.client.update_uid(uid)
                    print(f"    [+] 获取到 uid: {uid}")
                    return
            except Exception as e:
                print(f"    [-] aiotieba 获取 uid 失败: {e}")

            print("    [-] 无法获取 uid，某些功能可能受影响")

    # ========== 公共方法 ==========

    def login(self) -> Dict:
        """
        执行登录流程

        Returns:
            登录结果字典
        """
        authenticator = Authenticator(self.client, self.config)
        result = authenticator.login(
            wait_time=self.login_wait_time,
            method=self.login_method,
            login_method=self.login_state_method,
        )
        return result.to_dict()

    def query_contacts(self, phones: Dict[str, str]) -> Dict:
        """
        查询通讯录匹配用户

        Args:
            phones: 手机号字典 {phone: name}

        Returns:
            API 响应结果
        """
        return self.contacts_query.query(phones)

    def search_user(self, keyword: str, encrypt: int = 0, need_relation: int = 1,
                    vcode: Optional[str] = None, vcode_input: Optional[str] = None) -> Dict:
        """
        搜索用户（支持用户名、手机号、UK）

        Args:
            keyword: 搜索关键词（用户名/手机号/UK）
            encrypt: 是否加密 (1=加密, 0=不加密，默认0)
            need_relation: 是否需要关系信息 (1=需要, 0=不需要，默认1)
            vcode: 验证码 (可选)
            vcode_input: 验证码输入 (可选)

        Returns:
            API 响应结果
        """
        return self.user_search.search(keyword, encrypt, need_relation, vcode, vcode_input)

    # ========== 兼容属性 ==========

    @property
    def bduss(self) -> str:
        return self.client.bduss

    @property
    def stoken(self) -> str:
        return self.client.stoken

    @property
    def uid(self) -> Optional[str]:
        return self.client.uid

    @property
    def pansc(self) -> Optional[str]:
        return self.client.pansc
