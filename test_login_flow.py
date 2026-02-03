# -*- coding: utf-8 -*-
"""
测试模拟百度网盘正常登录流程
通过 Frida RPC 调用 SapiContext.setCurrentAccount() 设置登录状态
"""

import sys
import frida

def on_message(message, data):
    if message['type'] == 'send':
        print(f"[*] {message['payload']}")
    elif message['type'] == 'error':
        print(f"[-] Error: {message}")

def simulate_login(bduss, stoken, uid):
    """
    模拟正常登录流程

    1. 创建 SapiAccount 对象
    2. 设置 BDUSS, STOKEN, uid 等字段
    3. 调用 SapiContext.setCurrentAccount() 保存
    4. 调用 AccountUtils.m711_() 完成登录
    """

    script_code = """
    Java.perform(function() {
        try {
            // 获取必要的类
            var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
            var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
            var ActivityThread = Java.use("android.app.ActivityThread");

            // 获取 Context
            var context = ActivityThread.currentApplication();

            // 首先获取 SapiContext 实例 (使用 application context)
            var sapiContext = SapiContext.getInstance(context);
            send("1. SapiContext 实例获取成功");

            // 创建 SapiAccount 对象
            var account = SapiAccount.$new();
            account.bduss.value = "%s";
            account.stoken.value = "%s";
            account.uid.value = "%s";
            account.username.value = "test_user";
            account.displayname.value = "Test User";
            // 不设置空字符串的字段

            send("2. SapiAccount 对象创建成功");

            // 测试 toJSONObject
            var json = account.toJSONObject();
            if (json != null) {
                send("3. toJSONObject() 成功: " + json.toString());
            } else {
                send("3. toJSONObject() 返回 null！");
            }

            // 保存到 SapiContext
            sapiContext.setCurrentAccount(account);

            send("4. 已通过 SapiContext.setCurrentAccount() 保存账号");

            // 验证是否能通过 getCurrentAccount() 获取
            var savedAccount = sapiContext.getCurrentAccount();
            if (savedAccount != null) {
                send("5. getCurrentAccount() 返回: uid=" + savedAccount.uid.value);
            } else {
                send("5. getCurrentAccount() 返回 null！");
            }

            // 直接设置 AccountUtils 字段，绕过 m711_ 方法调用
            send("6. 尝试直接设置 AccountUtils 字段...");

            var utils = AccountUtils.ln();

            // 使用 Java reflection 直接设置私有字段
            var bdussField = utils.class.getDeclaredField("mBduss");
            bdussField.setAccessible(true);
            bdussField.set(utils, "%s");

            var uidField = utils.class.getDeclaredField("mUid");
            uidField.setAccessible(true);
            uidField.set(utils, "%s");

            var stokenField = utils.class.getDeclaredField("stoken");
            stokenField.setAccessible(true);
            stokenField.set(utils, "%s");

            var usernameField = utils.class.getDeclaredField("mUsername");
            usernameField.setAccessible(true);
            usernameField.set(utils, "test_user");

            send("7. AccountUtils 字段设置完成");

            // 验证登录状态
            var isLogin = AccountUtils.ln().isLogin();
            send("8. isLogin() = " + isLogin);

            if (isLogin) {
                var savedBduss = AccountUtils.ln().getBduss();
                var savedUid = AccountUtils.ln().getUid();
                send("9. 登录成功！uid=" + savedUid);
            }

            send({type: "success", isLogin: isLogin});

        } catch(e) {
            send({type: "error", message: e.toString() + "\\n" + e.stack});
        }
    });
    """ % (bduss, stoken, uid, bduss, uid, stoken)

    # 连接设备
    try:
        device = frida.get_usb_device(timeout=5)
        print("[*] 已连接到 USB 设备")

        # 查找百度网盘进程
        target_pid = None
        for proc in device.enumerate_processes():
            if proc.name == "百度网盘" or proc.name == "com.baidu.netdisk":
                target_pid = proc.pid
                break

        if not target_pid:
            print("[-] 未找到百度网盘进程，请确保应用正在运行")
            return False

        print(f"[*] 找到百度网盘进程: PID={target_pid}")

        # 附加进程
        session = device.attach(target_pid)
        script = session.create_script(script_code)
        script.on('message', on_message)
        script.load()

        print("[*] 脚本已加载，开始执行登录流程...")
        print("[*] 按 Ctrl+C 退出\\n")

        # 保持连接
        import time
        sys.stdin.read()

    except Exception as e:
        print(f"[-] 错误: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    # 从 baidu_config.py 读取配置
    import os
    config_path = os.path.join(os.path.dirname(__file__), "baidu_config.py")

    # 简单解析配置文件
    bduss = None
    stoken = None

    with open(config_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('BDUSS'):
                bduss = line.split('=')[1].strip().strip("'\"")
            elif line.startswith('STOKEN'):
                stoken = line.split('=')[1].strip().strip("'\"")

    # 获取 uid（需要从 API 获取）
    import hashlib
    import requests

    print("[*] 正在获取 uid...")
    bdstoken = hashlib.md5(bduss.encode('utf-8')).hexdigest()
    url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}"
    headers = {
        'Cookie': f'BDUSS={bduss}; STOKEN={stoken}',
        'User-Agent': 'netdisk;9.6.8;PC'
    }
    response = requests.get(url, headers=headers, timeout=10)
    uid = ""
    if response.text:
        data = eval(response.text)
        if data.get('errno') == 0:
            uid = data.get('bduuid', '') or data.get('uk', '') or data.get('uid', '')
            print(f"[+] 获取到 uid: {uid}")
        else:
            print(f"[-] 获取 uid 失败: {data}")
            import sys
            sys.exit(1)

    if not uid:
        print("[-] 无法获取 uid，退出")
        import sys
        sys.exit(1)

    print(f"[*] BDUSS: {bduss[:30]}...")
    print(f"[*] STOKEN: {stoken[:30]}...")
    print(f"[*] UID: {uid}")
    print()

    # 开始模拟登录
    simulate_login(bduss, stoken, uid)
