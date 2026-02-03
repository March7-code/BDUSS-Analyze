# -*- coding: utf-8 -*-
import frida
import json
import sys
import time
import asyncio

DEVICE_ID = "127.0.0.1:16384"
PACKAGE = "com.baidu.netdisk"

# 连接设备
device = frida.get_device(DEVICE_ID)
print(f"[+] 已连接设备: {device.name}")

# Spawn 应用
print(f"[*] 启动应用: {PACKAGE}")
pid = device.spawn([PACKAGE])
print(f"[+] PID: {pid}")

session = device.attach(pid)
print("[+] 已附加")

# 加载脚本
with open('frida/login_sapi.js', 'r', encoding='utf-8') as f:
    script_code = f.read()

script = session.create_script(script_code)

msgs = []
def on_message(msg, data):
    msgs.append(msg)
    if msg.get('type') == 'send':
        print(msg.get('payload'))
    else:
        print(msg)

script.on('message', on_message)
script.load()
print("[+] 脚本已加载")

# 恢复应用
device.resume(pid)
print("[+] 应用已恢复")

# 等待脚本初始化 (需要等待应用完全启动)
print("[*] 等待应用初始化 (5秒)...")
time.sleep(5)

# 读取配置
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

account = config['accounts'][0]

print("\n[*] ========== 调用登录 ==========")
print(f"    bduid: {account['bduid']}")
print(f"    username: {account['username']}")

# 调用登录 (使用 exports_sync 因为脚本返回 Promise)
async def do_login():
    loop = asyncio.get_event_loop()
    result = await script.exports.login(
        account['bduss'],
        account['stoken'],
        account['ptoken'],
        account['bduid'],
        account['username']
    )
    return result

# 使用同步方式
result = script.exports_sync.login(
    account['bduss'],
    account['stoken'],
    account['ptoken'],
    account['bduid'],
    account['username']
)

print("\n[*] ========== 登录结果 ==========")
print(json.dumps(result, ensure_ascii=False, indent=2))

print("\n[!] 请在应用中检查登录状态")
print("[!] 按 Ctrl+C 退出...")

try:
    sys.stdin.read()
except KeyboardInterrupt:
    pass

session.detach()
