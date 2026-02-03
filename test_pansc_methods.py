# -*- coding: utf-8 -*-
"""
测试多种方式触发PANPSC获取
"""
import sys
import time
import frida

# 读取配置
try:
    exec(open('baidu_config.py', encoding='utf-8').read())
except Exception as e:
    print(f"[-] 无法读取配置文件: {e}")
    sys.exit(1)

def on_message(message, data):
    if message['type'] == 'send':
        msg = message['payload']
        if isinstance(msg, dict):
            if msg.get('type') == 'success':
                pansc = msg.get('pansc', '')
                if pansc:
                    print(f"[+] PANPSC: {pansc}")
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
print(f"[*] UID: {uid}")

script_code = """
Java.perform(function() {
    try {
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        var AccountService = Java.use("com.baidu.netdisk.account.service.__");
        var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
        var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
        var Config = Java.use("com.baidu.netdisk.kernel.architecture.config.____");
        var ActivityThread = Java.use("android.app.ActivityThread");

        var context = ActivityThread.currentApplication();
        var sapiContext = SapiContext.getInstance(context);

        // 1. 设置登录状态
        var account = SapiAccount.$new();
        account.bduss = "%s";
        account.stoken = "%s";
        account.ptoken = "%s";  // 关键！webLogin 需要 ptoken
        account.uid = "%s";
        account.username = "test_user";
        account.displayname = "Test";

        sapiContext.setCurrentAccount(account);

        var utils = AccountUtils.ln();
        var JString = Java.use("java.lang.String");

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
        usernameField.set(utils, JString.$new("test_user"));

        send("1. 登录状态已设置, isLogin=" + utils.isLogin());

        // 2. 尝试多种方式触发PANPSC获取
        send("2. 开始触发PANPSC获取...");

        var bduss = utils.getBduss();
        var uid2 = utils.getUid();
        var Intent = Java.use("android.content.Intent");

        // 方式1: VIP状态查询 - 直接启动服务
        try {
            var intent1 = Intent.$new();
            intent1.setClassName("com.baidu.netdisk", "com.baidu.netdisk.account.service.__");
            intent1.setAction("com.baidu.netdisk.vip.ACTION_IS_VIP");
            intent1.putExtra("com.baidu.netdisk.extra.BDUSS", bduss);
            intent1.putExtra("com.baidu.netdisk.extra.UID", uid2);
            context.startService(intent1);
            send("   [方式1] VIP查询服务已启动");
        } catch(e) {
            send("   [方式1] 失败: " + e.toString());
        }

        // 方式2: 权益变化查询
        try {
            var intent2 = Intent.$new();
            intent2.setClassName("com.baidu.netdisk", "com.baidu.netdisk.account.service.__");
            intent2.setAction("com.baidu.netdisk.ACTION_GET_EXERCISE_WHEN_PRIVILEGE_CHANGED");
            intent2.putExtra("com.baidu.netdisk.extra.BDUSS", bduss);
            intent2.putExtra("com.baidu.netdisk.extra.UID", uid2);
            context.startService(intent2);
            send("   [方式2] 权益变化查询已启动");
        } catch(e) {
            send("   [方式2] 失败: " + e.toString());
        }

        // 方式3: 过期消息查询
        try {
            var intent3 = Intent.$new();
            intent3.setClassName("com.baidu.netdisk", "com.baidu.netdisk.account.service.__");
            intent3.setAction("com.baidu.netdisk.vip.GET_VIP_OVERDUE_MSG");
            intent3.putExtra("com.baidu.netdisk.extra.BDUSS", bduss);
            intent3.putExtra("com.baidu.netdisk.extra.UID", uid2);
            intent3.putExtra("com.baidu.netdisk.vip.extra.VIP_OVERDUE_LAST_MSG_TIME", 0);
            context.startService(intent3);
            send("   [方式3] 过期消息查询已启动");
        } catch(e) {
            send("   [方式3] 失败: " + e.toString());
        }

        send("3. 已触发所有方式，等待异步请求完成...");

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
        print("[-] 未找到百度网盘进程")
        sys.exit(1)

    print(f"[*] 找到百度网盘进程: PID={target_pid}")

    session = device.attach(target_pid)
    script = session.create_script(script_code)
    script.on('message', on_message)
    script.load()

    print("[*] 脚本已加载，等待执行完成...")
    print("[*] 等待时间约10秒...")

    time.sleep(15)  # 等待异步操作完成

except Exception as e:
    print(f"[-] 错误: {e}")
    import traceback
    traceback.print_exc()
