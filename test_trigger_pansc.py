# -*- coding: utf-8 -*-
"""
测试触发 AccountService.m742_() 来获取 PANPSC
"""
import sys
import frida

def on_message(message, data):
    if message['type'] == 'send':
        print(f"[*] {message['payload']}")
    elif message['type'] == 'error':
        print(f"[-] Error: {message}")

# 读取配置
bduss = "jg5elZGMnFwczd4ek42ZmI2Qnp4Z1dJZnBBamVnb1RMcGFIcUpDbFNLZzE0bmRwSVFBQUFBJCQAAAAAAQAAAAEAAABBfsugZ2VqdmZjNDczOQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADVVUGk1VVBpR"
stoken = "100e6b080f276d9e18c0e73ac3adf3cd27c84fee876873e00917391f8db24635"

# 获取 uid
import hashlib
import requests
bdstoken_hash = hashlib.md5(bduss.encode('utf-8')).hexdigest()
url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken_hash}"
headers = {'Cookie': f'BDUSS={bduss}; STOKEN={stoken}', 'User-Agent': 'netdisk;9.6.8;PC'}
response = requests.get(url, headers=headers, timeout=10)
import json
data = json.loads(response.text)
uid = data.get('bduuid') or data.get('uk') or data.get('uid', '')
print(f"[*] UID: {uid}")

script_code = """
Java.perform(function() {
    try {
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        var AccountService = Java.use("com.baidu.netdisk.account.service.__");
        var ActivityThread = Java.use("android.app.ActivityThread");
        var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
        var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
        var JString = Java.use("java.lang.String");

        var context = ActivityThread.currentApplication();
        var sapiContext = SapiContext.getInstance(context);

        // 1. 创建 SapiAccount 并保存
        var account = SapiAccount.$new();
        account.bduss.value = "%s";
        account.stoken.value = "%s";
        account.uid.value = "%s";
        account.username.value = "test_user";
        account.displayname.value = "Test";

        sapiContext.setCurrentAccount(account);
        send("1. SapiAccount 已保存到 SapiContext");

        // 2. 使用反射设置 AccountUtils ��段
        var utils = AccountUtils.ln();
        var jBduss = JString.$new("%s");
        var jUid = JString.$new("%s");
        var jStoken = JString.$new("%s");
        var jUsername = JString.$new("test_user");

        var bdussField = utils.class.getDeclaredField("mBduss");
        bdussField.setAccessible(true);
        bdussField.set(utils, jBduss);

        var uidField = utils.class.getDeclaredField("mUid");
        uidField.setAccessible(true);
        uidField.set(utils, jUid);

        var stokenField = utils.class.getDeclaredField("stoken");
        stokenField.setAccessible(true);
        stokenField.set(utils, jStoken);

        var usernameField = utils.class.getDeclaredField("mUsername");
        usernameField.setAccessible(true);
        usernameField.set(utils, jUsername);

        send("2. AccountUtils 字段已设置");

        // 3. 调用 AccountService.m742_() 触发网络请求获取 PANPSC
        send("3. 调用 AccountService.m742_()...");
        AccountService.m742_(context, null);

        send("4. AccountService.m742_() 调用完成");

        // 4. 检查 PANPSC 是否已保存
        var Config = Java.use("com.baidu.netdisk.kernel.architecture.config.C_");
        var prefs = Config.yB();
        var pansc = prefs.getString("PANPSC_KEY", null);

        if (pansc != null) {
            send("5. PANPSC 已保存: " + pansc.substring(0, 20) + "...");
        } else {
            send("5. PANPSC 未找到");
        }

        send({type: "success", isLogin: utils.isLogin(), pansc: pansc});

    } catch(e) {
        send({type: "error", message: e.toString() + "\\n" + e.stack});
    }
});
""" % (bduss, stoken, uid, bduss, uid, stoken)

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
        print("[-] 未找到百度网盘进程")
        sys.exit(1)

    print(f"[*] 找到百度网盘进程: PID={target_pid}")

    session = device.attach(target_pid)
    script = session.create_script(script_code)
    script.on('message', on_message)
    script.load()

    print("[*] 脚本已加载，等待执行完成...")

    import time
    time.sleep(10)  # 等待异步操作完成

except Exception as e:
    print(f"[-] 错误: {e}")
    import traceback
    traceback.print_exc()
