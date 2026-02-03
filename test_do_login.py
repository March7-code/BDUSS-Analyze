# -*- coding: utf-8 -*-
from api import BaiduContactsAPI
from baidu_config import BDUSS, STOKEN, CUID

print('[*] Init API...')
api = BaiduContactsAPI(BDUSS, STOKEN, CUID, use_frida=True, enable_login=False)

# Test do_login (legacy RPC) - 使用 aiotieba 的 uid/user_name
print('[*] Test do_login...')
import asyncio
import aiotieba as tb


async def get_self():
    async with tb.Client(BDUSS) as client:
        info = await client.get_self_info(tb.ReqUInfo.ALL)
        return str(info.user_id), str(info.user_name)


try:
    uid, user_name = asyncio.run(get_self())
except RuntimeError:
    loop = asyncio.new_event_loop()
    try:
        uid, user_name = loop.run_until_complete(get_self())
    finally:
        loop.close()

print('[*] UID:', uid)
print('[*] user_name:', user_name)

result = api.config.rand_generator.do_login(BDUSS, STOKEN, uid, user_name)
print('[+] do_login result:', result)
