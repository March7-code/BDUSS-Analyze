# -*- coding: utf-8 -*-
"""
辅助函数模���
"""

import json
import hashlib
import requests
from typing import Dict, Optional


def fetch_uid_from_xpan(bduss: str, stoken: str) -> Optional[str]:
    """
    从 pan.baidu.com 获取 uid（无需额外依赖）

    Args:
        bduss: 百度 BDUSS
        stoken: 百度 STOKEN

    Returns:
        uid 字符串，失败返回 None
    """
    try:
        bdstoken = hashlib.md5(bduss.encode('utf-8')).hexdigest()
        url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}"
        headers = {
            'Cookie': f'BDUSS={bduss}; STOKEN={stoken}',
            'User-Agent': 'netdisk;9.6.8;PC'
        }
        response = requests.get(url, headers=headers, timeout=10)
        data = json.loads(response.text or "{}")
        uid = data.get('bduuid') or data.get('uk') or data.get('uid', '')
        if not uid:
            return None
        return str(uid)
    except Exception:
        return None


def fetch_self_userinfo_from_aiotieba(bduss: str) -> Optional[Dict[str, str]]:
    """
    通过 aiotieba 获取“当前账号”的 user_id 和 user_name。

    Returns:
        {'uid': str, 'user_name': str} 或 None
    """
    try:
        import asyncio
        import aiotieba as tb

        async def get_info():
            async with tb.Client(bduss) as client:
                info = await client.get_self_info(tb.ReqUInfo.ALL)
                uid = str(getattr(info, "user_id", "") or "")
                user_name = str(getattr(info, "user_name", "") or "")
                return uid, user_name

        try:
            uid, user_name = asyncio.run(get_info())
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                uid, user_name = loop.run_until_complete(get_info())
            finally:
                loop.close()

        if not uid or not user_name:
            return None
        return {"uid": uid, "user_name": user_name}
    except Exception:
        return None


def validate_bduss(bduss: str, stoken: str) -> Dict:
    """
    验证 BDUSS 和 STOKEN 是否有效

    Args:
        bduss: 百度 BDUSS
        stoken: 百度 STOKEN

    Returns:
        验证结果字典: {
            'valid': bool,
            'errno': int,
            'errmsg': str,
            'message': str
        }
    """
    try:
        bdstoken = hashlib.md5(bduss.encode('utf-8')).hexdigest()
        url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}"
        headers = {
            'Cookie': f'BDUSS={bduss}; STOKEN={stoken}',
            'User-Agent': 'netdisk;9.6.8;PC'
        }
        response = requests.get(url, headers=headers, timeout=10)

        if response.text:
            data = json.loads(response.text)
            errno = data.get('errno', -1)
            errmsg = data.get('errmsg', '')

            if errno == 0:
                return {
                    'valid': True,
                    'errno': 0,
                    'errmsg': '',
                    'message': 'BDUSS 验证成功'
                }
            elif errno == -6:
                return {
                    'valid': False,
                    'errno': -6,
                    'errmsg': errmsg,
                    'message': f'BDUSS 无效或已过期 (errno={errno})'
                }
            else:
                return {
                    'valid': False,
                    'errno': errno,
                    'errmsg': errmsg,
                    'message': f'BDUSS 验证失败: {errmsg} (errno={errno})'
                }
    except Exception as e:
        return {
            'valid': False,
            'errno': -999,
            'errmsg': str(e),
            'message': f'BDUSS 验证异常: {e}'
        }

    return {
        'valid': False,
        'errno': -1,
        'errmsg': 'Unknown error',
        'message': 'BDUSS 验证失败'
    }
