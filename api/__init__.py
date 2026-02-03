# -*- coding: utf-8 -*-
"""
百度网盘通讯录查询 API 模块

使用示例:
    from api import BaiduContactsAPI, ContactQuery, validate_bduss

    # 创建 API 客户端
    api = BaiduContactsAPI(bduss, stoken, cuid)
    result = api.query_contacts({'13800138000': 'Test'})

    # 或使用查询器
    query = ContactQuery(api)
    query.query_phones({'13800138000': 'Test'})
"""

# 加密模块
from .encryption import BaiduRC4, RC4_KEY

# Frida RPC 模块
from .frida_rpc import (
    BaiduRandGenerator,
    extract_credentials_from_app,
    FRIDA_AVAILABLE,
    fetch_pansc_via_frida,
    login_and_get_pansc,
)

# 辅助函数
from .helpers import validate_bduss

# 主客户端
from .client import BaiduContactsAPI

# VCF 模块
from .vcf import VCFReader, ResultSaver

# 进度管理
from .progress_manager import (
    save_progress,
    load_progress,
    clear_progress,
    ProgressManager,
    PROGRESS_FILE,
)

# 账号管理
from .account_manager import (
    AccountManager,
    Account,
    load_account,
    list_accounts as list_accounts_api,
)

# 查询器
from .query import ContactQuery, TQDM_AVAILABLE

__all__ = [
    # 加密
    'BaiduRC4',
    'RC4_KEY',
    # Frida RPC
    'BaiduRandGenerator',
    'extract_credentials_from_app',
    'FRIDA_AVAILABLE',
    'fetch_pansc_via_frida',
    'login_and_get_pansc',
    # 辅助函数
    'validate_bduss',
    # 主客户端
    'BaiduContactsAPI',
    # VCF
    'VCFReader',
    'ResultSaver',
    # 进度
    'save_progress',
    'load_progress',
    'clear_progress',
    'print_resume_command',
    'PROGRESS_FILE',
    # 查询器
    'ContactQuery',
    'TQDM_AVAILABLE',
]

__version__ = '2.0.0'
