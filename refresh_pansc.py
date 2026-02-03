# -*- coding: utf-8 -*-
"""
PANPSC 刷新工具

当PANPSC过期或失效时，使用此工具刷新PANPSC。

使用方法:
    python refresh_pansc.py

注意: 需要手机已连接USB，并且百度网盘APP正在运行。
"""
import sys
import time
import frida

def on_message(message, data):
    if message['type'] == 'send':
        msg = message['payload']
        if isinstance(msg, dict):
            if msg.get('type') == 'success':
                pansc = msg.get('pansc', '')
                if pansc:
                    print(f"[+] 成功获取 PANPSC: {pansc[:30]}...")
                else:
                    print(f"[+] {msg}")
            elif msg.get('type') == 'error':
                print(f"[-] 错误: {msg.get('message')}")
            else:
                print(f"[*] {msg}")
        else:
            print(f"[*] {msg}")
    elif message['type'] == 'error':
        print(f"[-] Frida Error: {message}")

# 读取配置
try:
    exec(open('baidu_config.py', encoding='utf-8').read())
except Exception as e:
    print(f"[-] 无法读取配置文件: {e}")
    sys.exit(1)

# 获取 uid
import hashlib
import requests
bdstoken_hash = hashlib.md5(BDUSS.encode('utf-8')).hexdigest()
url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken_hash}"
headers = {'Cookie': f'BDUSS={BDUSS}; STOKEN={STOKEN}', 'User-Agent': 'netdisk;9.6.8;PC'}
response = requests.get(url, headers=headers, timeout=10)
import json
data = json.loads(response.text)
uid = data.get('bduuid') or data.get('uk') or data.get('uid', '')
if not uid:
    print("[-] 无法获取 uid，请检查 BDUSS 是否有效")
    sys.exit(1)
print(f"[*] UID: {uid}")

# Frida 脚本 - 使用 Intent 直接启动服务
script_code = """
Java.perform(function() {
    try {
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
        var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
        var Config = Java.use("com.baidu.netdisk.kernel.architecture.config.____");
        var ActivityThread = Java.use("android.app.ActivityThread");
        var Intent = Java.use("android.content.Intent");
        var JString = Java.use("java.lang.String");

        var context = ActivityThread.currentApplication();
        var sapiContext = SapiContext.getInstance(context);
        var prefs = Config.yB();

        // 清除旧的 PANPSC
        var oldPansc = prefs.getString("PANPSC_KEY", null);
        if (oldPansc) {
            send("旧的 PANPSC: " + oldPansc.substring(0, 20) + "...");
        }

        // 设置登录状态
        var account = SapiAccount.$new();
        account.bduss = "%s";
        account.stoken = "%s";
        account.ptoken = "%s";  // 关键！webLogin 需要 ptoken
        account.uid = "%s";
        account.username = "user";
        account.displayname = "User";

        sapiContext.setCurrentAccount(account);

        var utils = AccountUtils.ln();

        var bdussField = utils.class.getDeclaredField("mBduss");
        bdussField.setAccessible(true);
        bdussField.set(utils, JString.$new("%s"));

        var uidField = utils.class.getDeclaredField("mUid");
        uidField.setAccessible(true);
        uidField.set(utils, JString.$new("%s"));

        var stokenField = utils.class.getDeclaredField("stoken");
        stokenField.setAccessible(true);
        stokenField.set(utils, JString.$new("%s"));

        var usernameField = utils.class.getDeclaredField("mUsername");
        usernameField.setAccessible(true);
        usernameField.set(utils, JString.$new("user"));

        send("登录状态已设置, isLogin=" + utils.isLogin());

        // 使用 Intent 直接启动 VIP 查询服务
        send("开始触发 PANPSC 刷新...");

        var bduss = utils.getBduss();
        var uid2 = utils.getUid();

        // 方式1: 使用 Intent 启动服务
        try {
            var intent = Intent.$new();
            intent.setClassName("com.baidu.netdisk", "com.baidu.netdisk.account.service.__");
            intent.setAction("com.baidu.netdisk.vip.ACTION_IS_VIP");
            intent.putExtra("com.baidu.netdisk.extra.BDUSS", bduss);
            intent.putExtra("com.baidu.netdisk.extra.UID", uid2);
            context.startService(intent);
            send("[方式1] VIP查询服务已启动");
        } catch(e) {
            send("[方式1] 失败: " + e.toString());
        }

        // 方式2: 直接调用 AccountService 方法
        try {
            var AccountService = Java.use("com.baidu.netdisk.account.service.__");
            AccountService.m742_(context, null);
            send("[方式2] AccountService.m742_() 已调用");
        } catch(e) {
            send("[方式2] 失败: " + e.toString());
        }

    } catch(e) {
        send({type: "error", message: e.toString() + "\\n" + e.stack});
    }
});
""" % (BDUSS, STOKEN, STOKEN, uid, BDUSS, uid, STOKEN)

# 连接设备
try:
    device = frida.get_usb_device(timeout=5)
    print("[*] 已连接到 USB 设备")

    target_pid = None
    for proc in device.enumerate_processes():
        if proc.name == "百度网盘" or proc.name == "com.baidu.netdisk":
            target_pid = proc.pid
            break

    if not target_pid:
        print("[-] 未找到百度网盘进程，请确保应用正在运行")
        sys.exit(1)

    print(f"[*] 找到百度网盘进程: PID={target_pid}")

    session = device.attach(target_pid)
    script = session.create_script(script_code)
    script.on('message', on_message)
    script.load()

    print("[*] 脚本已加载，等待 PANPSC 刷新...")
    print("[*] 请等待约 8-10 秒...\n")

    # 等待异步操作完成
    time.sleep(10)

    # 检查结果
    check_script = """
Java.perform(function() {
    try {
        var Config = Java.use("com.baidu.netdisk.kernel.architecture.config.____");
        var prefs = Config.yB();
        var pansc = prefs.getString("PANPSC_KEY", null);

        if (pansc != null) {
            send({type: "success", pansc: pansc, message: "PANPSC 刷新成功!"});
        } else {
            send({type: "failed", message: "PANPSC 未获取到"});
        }
    } catch(e) {
        send({type: "error", message: e.toString()});
    }
});
"""

    check_rpc = session.create_script(check_script)
    check_rpc.on('message', on_message)
    check_rpc.load()

    time.sleep(2)

except Exception as e:
    print(f"[-] 错误: {e}")
    import traceback
    traceback.print_exc()

print("\n[*] 刷新完成!")
print("[*] 如果成功获取到 PANPSC，可以将其添加到 baidu_config.py 中")
