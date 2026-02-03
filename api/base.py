# -*- coding: utf-8 -*-
"""
百度网盘 API - 基础客户端
"""

import hashlib
from typing import Optional


class BaiduAPIClient:
    """百度网盘 API 基础客户端"""

    def __init__(self, bduss: str, stoken: str, cuid: Optional[str] = None,
                 devuid: Optional[str] = None, firstlaunchtime: Optional[str] = None,
                 pansc: Optional[str] = None, bdpp_ndid: Optional[str] = None,
                 bdpp_gid: Optional[str] = None, uid: Optional[str] = None,
                 ptoken: Optional[str] = None, debug: bool = False):
        """
        初始化基础客户端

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
            ptoken: 百度 PTOKEN (可选，用于 webLogin)
            debug: 是否打印调试信息 (默认 False)
        """
        self.bduss = bduss
        self.stoken = stoken
        self.cuid = cuid
        self.devuid = devuid
        self.firstlaunchtime = firstlaunchtime
        self.pansc = pansc
        self.bdpp_ndid = bdpp_ndid
        self.bdpp_gid = bdpp_gid
        self.uid = uid
        self.ptoken = ptoken
        self.debug = debug

    def get_bdstoken(self) -> str:
        """从BDUSS生成bdstoken (MD5)"""
        return hashlib.md5(self.bduss.encode('utf-8')).hexdigest()

    def get_cookie_header(self) -> str:
        """
        构建请求用的 Cookie 头
        顺序必须与抓包一致: BDUSS, PANPSC, STOKEN, BDPP_NDID, BDPP_GID
        """
        parts = [f"BDUSS={self.bduss}"]
        if self.pansc:
            parts.append(f"PANPSC={self.pansc}")
        parts.append(f"STOKEN={self.stoken}")
        if self.bdpp_ndid:
            parts.append(f"BDPP_NDID={self.bdpp_ndid}")
        # BDPP_GID 必须始终包含（即使为空）
        parts.append(f"BDPP_GID={self.bdpp_gid or ''}")
        return "; ".join(parts)

    def update_pansc(self, pansc: str):
        """更新 PANPSC"""
        self.pansc = pansc

    def update_uid(self, uid: str):
        """更新 UID"""
        self.uid = uid

    def update_ptoken(self, ptoken: str):
        """更新 PTOKEN"""
        self.ptoken = ptoken
