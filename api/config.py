# -*- coding: utf-8 -*-
"""
百度网盘 API - 请求配置管理
"""

import time
import random
import socket
import base64
import urllib.parse
import threading
from typing import Optional, Dict
from .frida_rpc import BaiduRandGenerator, FRIDA_AVAILABLE


class RequestConfig:
    """请求配置管理类"""

    # 固定常量
    APP_ID = '250528'
    USER_AGENT = 'netdisk;9.6.8;22041216C;android-android;12;JSbridge4.0.0'
    CHANNEL = 'android_12_22041216C_bd-netdisk_1001190i'
    VERSION = '9.6.8'
    CLIENTTYPE = '1'

    def __init__(self, client, fixed_timestamp: Optional[str] = None,
                 fixed_logid: Optional[str] = None,
                 fixed_rand: Optional[str] = None):
        """
        初始化请求配置

        Args:
            client: BaiduAPIClient 实例
            fixed_timestamp: 固定时间戳（用于调试）
            fixed_logid: 固定 logid（用于调试）
            fixed_rand: 固定 rand（用于调试）
        """
        self.client = client
        self.fixed_timestamp = fixed_timestamp
        self.fixed_logid = fixed_logid
        self.fixed_rand = fixed_rand

        # Frida RPC 生成器
        self.rand_generator: Optional[BaiduRandGenerator] = None
        self.use_frida = False
        self._rand_lock = threading.Lock()

    def init_frida(self, for_login: bool = False) -> bool:
        """
        初始化 Frida RPC

        Args:
            for_login: 是否用于登录（需要连接到应用）

        Returns:
            是否成功初始化
        """
        if not FRIDA_AVAILABLE:
            return False

        self.rand_generator = BaiduRandGenerator()
        if self.rand_generator.connect():
            self.use_frida = True
            return True
        return False

    def get_timestamp(self) -> str:
        """获取时间戳（毫秒）"""
        if self.fixed_timestamp:
            return self.fixed_timestamp
        return str(int(time.time() * 1000))

    def get_logid(self) -> str:
        """生成 logid 参数"""
        if self.fixed_logid:
            return self.fixed_logid

        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except:
            local_ip = "127.0.0.1"

        logid_str = f"{int(time.time()*1000)},{local_ip},{random.randint(0, 999999)}"
        return base64.b64encode(logid_str.encode('utf-8')).decode('utf-8')

    def get_rand(self, url: str, timestamp: str) -> str:
        """
        生成 rand 参数

        Args:
            url: 请求 URL（不含 rand）
            timestamp: 时间戳

        Returns:
            rand 值
        """
        if self.fixed_rand:
            return self.fixed_rand

        if self.use_frida and self.rand_generator:
            with self._rand_lock:
                rand = self.rand_generator.generate_rand(url, self.client.bduss, self.client.uid)
                if rand:
                    return rand

        # 备用算法（可能不正确）
        import hashlib
        uid = self.client.uid if self.client.uid else "1314532669"
        sk_decrypted = "ebrcUYiuxaZv2XGu7KIYKxUrqfnOfpDF"
        sha1_bduss = hashlib.sha1(self.client.bduss.encode('utf-8')).hexdigest()
        devuid = self.client.devuid if self.client.devuid else "000000000000000"
        rand_input = sha1_bduss + uid + sk_decrypted + timestamp + devuid
        return hashlib.sha1(rand_input.encode('utf-8')).hexdigest()

    def build_query_url_params(self) -> Dict[str, str]:
        """
        构建 query_contacts 接口的 URL 参数
        返回参数字典，顺序由调用方控制

        Returns:
            参数字典
        """
        timestamp = self.get_timestamp()
        logid = self.get_logid()

        params = {
            'devuid': self.client.devuid,
            'clienttype': self.CLIENTTYPE,
            'channel': self.CHANNEL,
            'version': self.VERSION,
            'logid': logid,
            'vip': '0',
            'firstlaunchtime': self.client.firstlaunchtime,
            'time': timestamp,
            'cuid': self.client.cuid,
            'network_type': 'wifi',
            'apn_id': '1_-1',
            'freeisp': '0',
            'queryfree': '1',
        }
        return params, timestamp, logid

    def build_query_url_string(self, params: Dict[str, str], rand: str) -> str:
        """
        按照正确顺序构建 URL 查询字符串
        顺序: devuid, clienttype, channel, version, logid, vip, firstlaunchtime, time, cuid, network_type, apn_id, freeisp, queryfree, rand

        Args:
            params: 参数字典
            rand: rand 值

        Returns:
            URL 查询字符串
        """
        parts = []

        # 按照固定顺序添加参数
        order = ['devuid', 'clienttype', 'channel', 'version', 'logid', 'vip',
                 'firstlaunchtime', 'time', 'cuid', 'network_type', 'apn_id',
                 'freeisp', 'queryfree']

        for key in order:
            value = params.get(key)
            if value is None:
                continue
            if key == 'cuid':
                # cuid 需要 URL 编码
                parts.append(f"{key}={urllib.parse.quote(value, safe='')}")
            elif key == 'logid':
                # logid 不进行 URL 编码
                parts.append(f"{key}={value}")
            else:
                parts.append(f"{key}={value}")

        # 最后添加 rand
        parts.append(f"rand={rand}")

        return '&'.join(parts)

    def get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            'User-Agent': self.USER_AGENT,
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
            'Accept-Encoding': 'gzip',
            'Host': 'pan.baidu.com',
            'Connection': 'Keep-Alive',
            'Cookie': self.client.get_cookie_header(),
        }
