# -*- coding: utf-8 -*-
"""
百度网盘 API - 通讯录���询模块
"""

import json
import base64
import urllib.parse
import requests
from typing import Dict, Optional

from .base import BaiduAPIClient
from .config import RequestConfig
from .encryption import BaiduRC4, RC4_KEY


class ContactsQuery:
    """通讯录查询器"""

    def __init__(self, client: BaiduAPIClient, config: RequestConfig,
                 fixed_user_list: Optional[str] = None):
        """
        初始化查询器

        Args:
            client: BaiduAPIClient 实例
            config: RequestConfig 实例
            fixed_user_list: 固定 user_list（用于调试）
        """
        self.client = client
        self.config = config
        self.fixed_user_list = fixed_user_list
        self.rc4 = BaiduRC4(RC4_KEY)

    def query(self, phones: Dict[str, str]) -> Dict:
        """
        查询通讯录匹配用户

        Args:
            phones: 手机号字典 {phone: name}

        Returns:
            API 响应结果
        """
        # 1. 准备 user_list
        user_list = self._prepare_user_list(phones)

        # 2. 构建 URL
        url = self._build_url()

        # 3. 构建 POST 参数
        post_params = self._build_post_params(user_list)

        # 4. 获取请求头
        headers = self.config.get_headers()

        # 5. 发送请求
        if self.client.debug:
            self._print_debug_info(url, headers, post_params)

        response = requests.post(url, data=post_params, headers=headers, timeout=30)

        if self.client.debug:
            self._print_response_debug(response)

        # 6. 解密响应
        return self._decrypt_response(response.text)

    def _prepare_user_list(self, phones: Dict[str, str]) -> str:
        """准备 user_list（加密或使用固定值）"""
        if self.fixed_user_list:
            if self.client.debug:
                print(f"[DEBUG] 使用固定 user_list: {self.fixed_user_list[:100]}...")
            return self.fixed_user_list

        # 加密手机号
        json_str = json.dumps(phones, separators=(',', ':'))
        encrypted_data = self.rc4.encrypt(json_str)
        return base64.b64encode(encrypted_data).decode('utf-8')

    def _build_url(self) -> str:
        """构建请求 URL（与 back/baidu_query_api.py 对齐，避免触发风控/状态异常）"""
        timestamp = self.config.get_timestamp()

        # 构建 URL 参数（顺序尽量与旧实现保持一致）
        url_params = {
            "clienttype": "1",
            "channel": self.config.CHANNEL,
            "version": self.config.VERSION,
            "vip": "0",
            "network_type": "wifi",
            "time": timestamp,
            "logid": self.config.get_logid(),
            "apn_id": "1_-1",
            "freeisp": "0",
            "queryfree": "1",
        }

        # 可选参数：只在有值时添加
        if self.client.devuid:
            url_params["devuid"] = self.client.devuid
        if self.client.cuid:
            url_params["cuid"] = self.client.cuid
        if self.client.firstlaunchtime:
            url_params["firstlaunchtime"] = self.client.firstlaunchtime

        base_url = f"https://pan.baidu.com/mbox/relation/query?{urllib.parse.urlencode(url_params)}"
        rand = self.config.get_rand(base_url, timestamp)
        url_params["rand"] = rand

        return f"https://pan.baidu.com/mbox/relation/query?{urllib.parse.urlencode(url_params)}"

    def _build_post_params(self, user_list: str) -> Dict[str, str]:
        """构建 POST 参数"""
        return {
            'appid': self.config.APP_ID,
            'user_list': user_list,
            'encrypt': '1',
            'need_relation': '1',
            'bdstoken': self.client.get_bdstoken(),
        }

    def _print_debug_info(self, url: str, headers: Dict, post_params: Dict):
        """打印调试信息"""
        print(f"\n[DEBUG] ===== 请求详情 =====")
        print(f"[DEBUG] URL: {url}")
        print(f"[DEBUG] Method: POST")
        print(f"[DEBUG] Headers:")
        for k, v in headers.items():
            print(f"  {k}: {v}")
        print(f"[DEBUG] Cookie 部分:")
        print(f"    BDUSS: {self.client.bduss}")
        print(f"    STOKEN: {self.client.stoken}")
        if self.client.pansc:
            print(f"    PANPSC: {self.client.pansc}")
        else:
            print(f"    PANPSC: (空)")
        if self.client.bdpp_ndid:
            print(f"    BDPP_NDID: {self.client.bdpp_ndid}")
        print(f"    BDPP_GID: {self.client.bdpp_gid or '(空)'}")
        print(f"[DEBUG] POST Data:")
        for k, v in post_params.items():
            print(f"  {k}: {v}")
        print(f"[DEBUG] ======================\n")

    def _print_response_debug(self, response: requests.Response):
        """打印响应调试信息"""
        print(f"\n[DEBUG] ===== 响应详情 =====")
        print(f"[DEBUG] Status Code: {response.status_code}")
        print(f"[DEBUG] Response Headers:")
        for k, v in response.headers.items():
            print(f"  {k}: {v}")
        print(f"[DEBUG] Response Content (原始字节，十六进制):")
        print(f"  {response.content.hex()}")
        print(f"[DEBUG] Response Content (原始字节，Base64):")
        print(f"  {base64.b64encode(response.content).decode('utf-8')}")
        print(f"[DEBUG] ======================\n")

    def _decrypt_response(self, response_text: str) -> Dict:
        """解密响应"""
        response_text = response_text.strip()
        if response_text.startswith('{'):
            return json.loads(response_text)

        try:
            # 尝试 Base64 解码后再 RC4 解密
            encrypted_data = base64.b64decode(response_text)
            decrypted_data = self.rc4.decrypt(encrypted_data)
            result = json.loads(decrypted_data)
            return result
        except Exception as e1:
            try:
                # 尝试直接 RC4 解密
                encrypted_data = response_text.encode('utf-8')
                decrypted_data = self.rc4.decrypt(encrypted_data)
                result = json.loads(decrypted_data.decode('utf-8'))
                return result
            except Exception as e2:
                if self.client.debug:
                    print(f"[DEBUG] 解密失败: Base64+RC4={e1}, 直接RC4={e2}")
                    print(f"[DEBUG] 原始响应: {repr(response_text[:100])}")
                # 返回错误信息
                return {
                    'errno': -1,
                    'errmsg': '解密响应失败',
                    'show_msg': '解密响应失败',
                }
