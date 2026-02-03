# -*- coding: utf-8 -*-
"""
用于调试 Frida 脚本模块拆分后的测试脚本：
- login: 只执行登录模块（api/frida_scripts/login.js）
- pansc: 只执行 PANPSC 模块（api/frida_scripts/pansc.js）
- full: 先 login 再 pansc（等价于 api.frida_rpc 的完整流程）

示例：
  python test_frida_modules.py full --account 1 --method all --wait 10
  python test_frida_modules.py login --login-method 0
  python test_frida_modules.py pansc --method 2 --wait 10
"""

import argparse
import sys
from typing import List, Optional, Tuple

from api import BaiduRandGenerator, AccountManager
def _fetch_self_via_aiotieba(bduss: str):
    import asyncio
    import aiotieba as tb

    async def get_self():
        async with tb.Client(bduss) as client:
            info = await client.get_self_info(tb.ReqUInfo.ALL)
            uid = str(getattr(info, "user_id", "") or "")
            user_name = str(getattr(info, "user_name", "") or "")
            return uid, user_name

    try:
        uid, user_name = asyncio.run(get_self())
    except RuntimeError:
        loop = asyncio.new_event_loop()
        try:
            uid, user_name = loop.run_until_complete(get_self())
        finally:
            loop.close()

    if not uid or not user_name:
        raise RuntimeError("aiotieba 未返回 uid/user_name")
    return uid, user_name
from baidu_db import BaiduUserDatabase

def _load_creds_from_args(account_line: Optional[int]) -> Tuple[str, str, str, Optional[str], Optional[str]]:
    # 统一从 baidu_config.py 读取默认值（兼容当前项目习惯）
    from baidu_config import BDUSS, STOKEN, ACCOUNT_FILE

    if account_line is None:
        # 尝试从配置读取 PTOKEN
        try:
            from baidu_config import PTOKEN
            return BDUSS, STOKEN, ACCOUNT_FILE, PTOKEN, None
        except ImportError:
            return BDUSS, STOKEN, ACCOUNT_FILE, None, None

    manager = AccountManager(ACCOUNT_FILE)
    account_obj = manager.load(account_line)
    if not account_obj:
        raise SystemExit(f"[-] 加载账号失败: 第 {account_line} 行")

    ptoken = account_obj.ptoken or None
    if ptoken:
        print(f"[+] 从账号文件中获取到 PTOKEN: {ptoken[:20]}...")

    cuid = account_obj.cuid or None

    return account_obj.bduss, account_obj.stoken, ACCOUNT_FILE, ptoken, cuid


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["login", "pansc", "full"], help="测试模式：login/pansc/full")
    parser.add_argument("--account", type=int, default=None, help="使用账号文件第 N 行（从 1 开始）")
    parser.add_argument("--method", default="1", help="PANPSC 触发方式：1/2/3/all（默认 1；兼容 4=3）")
    parser.add_argument("--login-method", type=int, default=0, help="登录方式：0/1/2/3/4（默认 0 自动）")
    parser.add_argument("--wait", type=int, default=10, help="等待时间（秒，默认 10）")
    parser.add_argument("--clear-first", action="store_true", help="触发前清除旧 PANPSC_KEY（便于验证是否由本次触发获取）")
    parser.add_argument("--save-db", action="store_true", help="获取到 PANPSC 后保存到数据库（baidu_config.DB_FILE）")
    args = parser.parse_args(argv)

    bduss, stoken, account_file, ptoken, cuid = _load_creds_from_args(args.account)
    if not bduss or not stoken:
        print("[-] BDUSS 或 STOKEN 为空，请检查 baidu_config.py 或账号文件")
        return 1

    try:
        uid, user_name = _fetch_self_via_aiotieba(bduss)
    except Exception as e:
        print(f"[-] 获取 uid/user_name 失败（aiotieba）: {e}")
        return 1

    print(f"[*] UID: {uid}")
    print(f"[*] user_name: {user_name}")
    if cuid:
        print(f"[*] cuid: {cuid}")
    gen = BaiduRandGenerator()

    if args.mode in ("login", "full"):
        print("\n=== LOGIN MODULE ===")
        login_res = gen.run_login_module(
            bduss=bduss,
            stoken=stoken,
            uid=uid,
            user_name=user_name,
            ptoken=ptoken,
            login_method=args.login_method,
            wait_time=args.wait,
            cuid=cuid,
        )
        print(f"[*] login_res.ok={login_res.get('ok')} error={login_res.get('error')}")

        info = gen.get_account_info() or {}
        print(f"[*] account_info.isLogin={info.get('isLogin')} uid={info.get('uid')}")

        if args.mode == "login":
            return 0 if login_res.get("ok") else 2

    print("\n=== PANPSC MODULE ===")
    pansc_res = gen.run_pansc_module(method=args.method, wait_time=args.wait, clear_first=args.clear_first)
    pansc = pansc_res.get("pansc") or ""
    print(f"[*] pansc_res.ok={pansc_res.get('ok')} error={pansc_res.get('error')}")
    if pansc:
        print(f"[+] PANPSC: {pansc}")
        print(f"[+] PANPSC length: {len(pansc)}")
        if args.save_db:
            from baidu_config import DB_FILE

            db = BaiduUserDatabase(DB_FILE)
            db.save_pansc(bduss, stoken, pansc)
            db.close()
            print(f"[+] PANPSC 已保存到数据库: {DB_FILE}")
        return 0

    # 兜底：直接读取（有时触发失败但缓存里已有）
    cached = gen.get_pansc() or ""
    if cached:
        print(f"[+] PANPSC(from prefs): {cached}")
        print(f"[+] PANPSC length: {len(cached)}")
        if args.save_db:
            from baidu_config import DB_FILE

            db = BaiduUserDatabase(DB_FILE)
            db.save_pansc(bduss, stoken, cached)
            db.close()
            print(f"[+] PANPSC 已保存到数据库: {DB_FILE}")
        return 0

    print("[-] 未获取到 PANPSC")
    return 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
