# -*- coding: utf-8 -*-
"""
百度网盘 API - 用户搜索模块
"""

import json
import base64
import zlib
import urllib.parse
import requests
from typing import Dict, Optional

from .base import BaiduAPIClient
from .config import RequestConfig


class UserSearch:
    """用户搜索器"""

    def __init__(self, client: BaiduAPIClient, config: RequestConfig):
        """
        初始化搜索器

        Args:
            client: BaiduAPIClient 实例
            config: RequestConfig 实例
        """
        self.client = client
        self.config = config

    def search(self, keyword: str, encrypt: int = 0, need_relation: int = 1,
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
        # 1. 准备 user_list
        user_list = self._prepare_user_list(keyword, encrypt)

        # 2. 构建 URL
        url = self._build_url()

        # 3. 构建 POST 参数
        post_params = {
            'appid': self.config.APP_ID,
            'user_list': user_list,
            'need_relation': str(need_relation),
            'encrypt': str(encrypt),
            'bdstoken': self.client.get_bdstoken(),
        }

        if vcode:
            post_params['vcode'] = vcode
        if vcode_input:
            post_params['input'] = vcode_input

        # 4. 获取请求头
        headers = self.config.get_headers()

        # 5. 发送请求
        response = requests.post(url, data=post_params, headers=headers, timeout=30)

        # 6. 解析响应
        return self._parse_response(response.text)

    def _prepare_user_list(self, keyword: str, encrypt: int) -> str:
        """准备 user_list"""
        user_list_json = json.dumps([keyword], separators=(',', ':'))

        if encrypt == 1:
            # 加密模式：Base64(压缩(UTF-8编码的JSON))
            compressed = zlib.compress(user_list_json.encode('utf-8'))
            return base64.b64encode(compressed).decode('utf-8')
        else:
            # 不加密模式：直接 JSON 数组
            return user_list_json

    def _build_url(self) -> str:
        """构建请求 URL"""
        timestamp = self.config.get_timestamp()
        logid = self.config.get_logid()

        params = {
            'clienttype': self.config.CLIENTTYPE,
            'channel': self.config.CHANNEL,
            'version': self.config.VERSION,
            'vip': '0',
            'network_type': 'wifi',
            'time': timestamp,
            'logid': logid,
        }

        if self.client.devuid:
            params['devuid'] = self.client.devuid
        if self.client.cuid:
            params['cuid'] = self.client.cuid
        if self.client.firstlaunchtime:
            params['firstlaunchtime'] = self.client.firstlaunchtime

        base_url = f"https://pan.baidu.com/api/user/search?{urllib.parse.urlencode(params)}"

        # 获取 rand
        rand = self.config.get_rand(base_url, timestamp)
        params['rand'] = rand

        return f"https://pan.baidu.com/api/user/search?{urllib.parse.urlencode(params)}"

    def _parse_response(self, response_text: str) -> Dict:
        """解析响应"""
        try:
            return json.loads(response_text)
        except:
            # 如果返回的不是 JSON，可能需要解密
            from .encryption import BaiduRC4, RC4_KEY
            rc4 = BaiduRC4(RC4_KEY)
            response_text = response_text.strip()
            if response_text.startswith('{'):
                return json.loads(response_text)
            encrypted_data = base64.b64decode(response_text)
            decrypted_data = rc4.decrypt(encrypted_data)
            return json.loads(decrypted_data)
