# -*- coding: utf-8 -*-
"""
结合之前成功的登录方案 - 测试登录功能
"""
import sys
import frida
import hashlib
import requests
import json

def on_message(message, data):
    if message['type'] == 'send':
        print(f"[*] {message['payload']}")
    elif message['type'] == 'error':
        print(f"[-] Error: {message}")

def native_login(bduss, stoken, uid):
    """
    完整登录流程：设置登录状态 + 获取 PANPSC
    """

    script_code = """
    Java.perform(function() {
        try {
            var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
            var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            var ActivityThread = Java.use("android.app.ActivityThread");

            // 获取 Context
            var context = ActivityThread.currentApplication();
            var sapiContext = SapiContext.getInstance(context);

            send("1. 创建并设置 SapiAccount...");

            // 创建 SapiAccount 并设置字段
            var account = SapiAccount.$new();
            account.bduss.value = "%s";
            account.stoken.value = "%s";
            account.uid.value = "%s";
            account.username.value = "user_%s";
            account.displayname.value = "User";

            // 保存到 SapiContext
            sapiContext.setCurrentAccount(account);

            send("2. 设置 AccountUtils 私有字段...");

            // 使用反射设置 AccountUtils 私有字段
            var utils = AccountUtils.ln();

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
            usernameField.set(utils, "user_%s");

            send("3. 验证登录状态...");

            var isLogin = utils.isLogin();
            var savedBduss = utils.getBduss();
            var savedUid = utils.getUid();

            send("4. isLogin() = " + isLogin);
            send("5. getBduss() = " + (savedBduss ? savedBduss.substring(0, 20) + "..." : "null"));
            send("6. getUid() = " + savedUid);

            if (isLogin) {
                send("7. 登录成功！等待可能的 PANPSC 获取...");

                // 延迟检查 PANPSC
                setTimeout(function() {
                    try {
                        var Config = Java.use("com.baidu.netdisk.kernel.architecture.config.____");
                        var prefs = Config.yB();
                        var pansc = prefs.getString("PANPSC_KEY", null);

                        if (pansc != null) {
                            send("8. [成功] PANPSC 已保存: " + pansc.substring(0, 30) + "...");
                            send({type: "success", isLogin: true, pansc: pansc});
                        } else {
                            send("9. [警告] PANPSC 未找到，尝试检查 Cookie...");
                            // 尝试检查 Cookie
                            try {
                                var CookieHelper = Java.use("com.baidu.netdisk.base.network.f");
                                var cookieStr = CookieHelper.eb("");
                                if (cookieStr.indexOf("PANPSC") >= 0) {
                                    send("9. [成功] Cookie 中包含 PANPSC");
                                    send({type: "success", isLogin: true, hasCookie: true});
                                } else {
                                    send("9. [失败] Cookie 中也不包含 PANPSC");
                                    send({type: "warning", isLogin: true, pansc: null});
                                }
                            } catch(e2) {
                                send("9. Cookie 检查失败: " + e2.toString());
                            }
                        }
                    } catch(e) {
                        send("9. 检查 PANPSC 时出错: " + e.toString());
                    }
                }, 5000);
            } else {
                send("7. [失败] 登录失败，无法继续获取 PANPSC");
                send({type: "error", isLogin: false});
            }

        } catch(e) {
            send({type: "error", message: e.toString() + "\\n" + e.stack});
        }
    });
    """ % (bduss, stoken, str(uid), str(uid)[-4:], bduss, str(uid), stoken, str(uid)[-4:])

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
            print("[-] 未找到百度网盘进程")
            return False

        print(f"[*] 找到百度网盘进程: PID={target_pid}")

        # 附加进程
        session = device.attach(target_pid)
        script = session.create_script(script_code)
        script.on('message', on_message)
        script.load()

        print("[*] 脚本已加载，执行登录流程...\n")

        # 等待异步操作完成
        import time
        time.sleep(15)

        print("\n[*] 执行完成")

    except Exception as e:
        print(f"[-] 错误: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    # 从 valid_bduss.txt 读取第一个有效账号
    import os
    valid_file = os.path.join(os.path.dirname(__file__), "valid_bduss.txt")

    if not os.path.exists(valid_file):
        print("[-] valid_bduss.txt 不存在，请先运行验证脚本")
        sys.exit(1)

    # 读取文件，跳过注释行和空行
    first_line = None
    with open(valid_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                first_line = line
                break

    if not first_line:
        print("[-] valid_bduss.txt 中没有有效账号")
        sys.exit(1)

    parts = first_line.split('----')
    if len(parts) < 4:
        print("[-] valid_bduss.txt 格式错误")
        sys.exit(1)

    username = parts[0]
    phone = parts[1]
    bduss = parts[2]
    stoken = parts[3]

    print(f"[*] 使用账号: {username}")
    print(f"[*] BDUSS: {bduss[:30]}...")

    # 获取 uid
    print("\n[*] 正在获取 uid...")
    bdstoken = hashlib.md5(bduss.encode('utf-8')).hexdigest()
    url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}"
    headers = {
        'Cookie': f'BDUSS={bduss}; STOKEN={stoken}',
        'User-Agent': 'netdisk;9.6.8;PC'
    }
    response = requests.get(url, headers=headers, timeout=10)
    uid = ""
    if response.text:
        try:
            data = json.loads(response.text)
            if data.get('errno') == 0:
                uid = data.get('bduuid', '') or data.get('uk', '') or data.get('uid', '')
                print(f"[+] 获取到 uid: {uid}")
            else:
                print(f"[-] 获取 uid 失败: {data}")
                sys.exit(1)
        except:
            print(f"[-] 解析响应失败")
            sys.exit(1)

    if not uid:
        print("[-] 无法获取 uid")
        sys.exit(1)

    print()
    native_login(bduss, stoken, uid)
