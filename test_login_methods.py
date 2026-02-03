# -*- coding: utf-8 -*-
"""
测试不同的登录设置方式

使用方法:
    # 测试指定登录方式
    python test_login_methods.py --login-method 1

    # 测试所有登录方式
    python test_login_methods.py --all

    # 使用指定账号测试
    python test_login_methods.py --login-method 1 --account 2

登录方式说明:
    1 - 使用 overload 调用 __ 方法 (正常流程)
    2 - 直接调用 __ 方法
    3 - 使用反射遍历所有方法找到 __ 方法
    4 - 直接设置 AccountUtils 字段 (绕过方法调用)
"""
import sys
import argparse
import frida
import time
import hashlib
import requests

# 读取配置
try:
    exec(open('baidu_config.py', encoding='utf-8').read())
except Exception as e:
    print(f"[-] 无法读取配置文件: {e}")
    sys.exit(1)


def get_uid(bduss, stoken):
    """获取 UID"""
    bdstoken_hash = hashlib.md5(bduss.encode('utf-8')).hexdigest()
    url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken_hash}"
    headers = {'Cookie': f'BDUSS={bduss}; STOKEN={stoken}', 'User-Agent': 'netdisk;9.6.8;PC'}
    response = requests.get(url, headers=headers, timeout=10)
    data = response.json()
    return data.get('bduuid') or data.get('uk') or data.get('uid', '')


def on_message(message, data):
    if message['type'] == 'send':
        msg = message['payload']
        if isinstance(msg, dict):
            msg_type = msg.get('type', 'info')
            msg_text = msg.get('message', '')
            if msg_type == 'success':
                print(f"    [+] {msg_text}")
            elif msg_type == 'error':
                print(f"    [-] 错误: {msg_text}")
            else:
                details = ", ".join(f"{k}={v}" for k, v in msg.items() if k not in ('type', 'message'))
                print(f"    [*] {msg_text}")
                if details:
                    print(f"        {details}")
        else:
            print(f"    [*] {msg}")
    elif message['type'] == 'error':
        print(f"    [-] Frida 错误: {message}")


def test_login_method(login_method, bduss, stoken, ptoken, uid):
    """测试指定的登录方法"""

    # 生成用户名和显示名
    username = f"user_{uid[-4:]}"
    displayname = f"百度用户_{uid[-4:]}"

    print(f"\n[*] 测试登录方式 {login_method}")
    print(f"    UID: {uid}")
    print(f"    Username: {username}")
    print(f"    Displayname: {displayname}")

    # 构建脚本 - 只使用指定的登录方式
    script_template = """
Java.perform(function() {
    try {
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
        var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
        var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
        var SapiUtils = Java.use("com.baidu.sapi2.utils.SapiUtils");
        var Config = Java.use("com.baidu.netdisk.kernel.architecture.config.____");
        var ActivityThread = Java.use("android.app.ActivityThread");
        var JString = Java.use("java.lang.String");
        var Thread = Java.use("java.lang.Thread");

        var context = ActivityThread.currentApplication();
        var sapiContext = SapiContext.getInstance(context);
        var prefs = Config.yB();

        // Step 1: 设置 SapiAccount
        var account = SapiAccount.$new();
        account.bduss.value = JString.$new("%s");
        account.stoken.value = JString.$new("%s");
        account.ptoken.value = JString.$new("%s");
        account.uid.value = JString.$new("%s");
        account.username.value = JString.$new("%s");
        account.displayname.value = JString.$new("%s");

        var isValid = SapiUtils.isValidAccount(account);
        send({type: "info", message: "SapiAccount 验证", isValid: isValid});

        sapiContext.setCurrentAccount(account);
        send({type: "info", message: "SapiContext.setCurrentAccount() 已调用"});

        // Step 2: 创建 AuthBean
        var authBean = AuthBean.$new();
        authBean.bduss.value = JString.$new("%s");
        authBean.stoken.value = JString.$new("%s");
        authBean.bduid.value = JString.$new("%s");
        authBean.passportUname.value = JString.$new("%s");
        authBean.osUsername.value = JString.$new("%s");
        authBean.phoenixToken.value = JString.$new("%s");
        authBean.firstLogin.value = JString.$new("1");
        authBean.client.value = JString.$new("android");

        var utils = AccountUtils.ln();
        send({type: "info", message: "登录前状态", isLogin: utils.isLogin(),
              bduss: utils.getBduss(), uid: utils.getUid()});

        // Step 3: 使用指定的登录方式
        var loginMethod = %d;
        var success = false;
        var errorMsg = "";

        if (loginMethod === 1) {
            // 方式1: 使用 overload 调用 __ 方法
            try {
                var underscoreMethod = utils["__"];
                if (underscoreMethod) {
                    var overloaded = underscoreMethod.overload('com.baidu.netdisk.account.model.AuthBean');
                    overloaded.call(utils, authBean);
                    success = true;
                    send({type: "info", message: "方式1: overload 调用成功"});
                }
            } catch(e) {
                errorMsg = e.toString();
            }
        }
        else if (loginMethod === 2) {
            // 方式2: 直接调用 __ 方法
            try {
                utils["__"](authBean);
                success = true;
                send({type: "info", message: "方式2: 直接调用成功"});
            } catch(e) {
                errorMsg = e.toString();
            }
        }
        else if (loginMethod === 3) {
            // 方式3: 使用反射遍历所有方法找到 __ 方法
            try {
                var methods = utils.class.getDeclaredMethods();
                for (var i = 0; i < methods.length; i++) {
                    var m = methods[i];
                    var methodName = m.getName();
                    if (methodName === "__") {
                        var paramTypes = m.getParameterTypes();
                        if (paramTypes.length === 1 &&
                            paramTypes[0].getName().equals("com.baidu.netdisk.account.model.AuthBean")) {
                            m.setAccessible(true);
                            m.invoke(utils, authBean);
                            success = true;
                            send({type: "info", message: "方式3: 反射调用成功"});
                            break;
                        }
                    }
                }
                if (!success) {
                    errorMsg = "未找到匹配的方法";
                }
            } catch(e) {
                errorMsg = e.toString();
            }
        }
        else if (loginMethod === 4) {
            // 方式4: 直接设置 AccountUtils 字段
            try {
                utils.mBduss.value = JString.$new("%s");
                utils.mUid.value = JString.$new("%s");
                utils.mUsername.value = JString.$new("%s");
                utils.stoken.value = JString.$new("%s");

                var commitMethod = utils["commit"];
                if (commitMethod) {
                    commitMethod.call(utils);
                }

                success = true;
                send({type: "info", message: "方式4: 直接设置字段成功"});
            } catch(e) {
                errorMsg = e.toString();
            }
        }

        if (!success) {
            send({type: "error", message: "登录失败: " + errorMsg});
        }

        // 等待异步操作完成
        Thread.sleep(2000);

        // Step 4: 检查登录状态
        var isLogin = utils.isLogin();
        var bduss2 = utils.getBduss();
        var uid2 = utils.getUid();
        var username2 = utils.getUserName();

        send({type: "info", message: "登录后状态", isLogin: isLogin,
              bduss: bduss2, uid: uid2, username: username2});

        // Step 5: 等待可能的异步PANPSC获取
        Thread.sleep(3000);

        // 最终检查 PANPSC
        var pansc = prefs.getString("PANPSC_KEY", null);
        if (pansc != null) {
            send({type: "success", message: "PANPSC 已获取", pansc: pansc.substring(0, 30) + "..."});
        } else {
            send({type: "info", message: "PANPSC 未获取到"});
        }

    } catch(e) {
        send({type: "error", message: e.toString() + "\\n" + e.stack});
    }
});
"""

    script_code = script_template % (
        bduss, stoken, ptoken, uid, username, displayname,
        bduss, stoken, uid, displayname, displayname, ptoken,
        login_method,
        bduss, uid, displayname, stoken  # 方式4 需要这些
    )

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
            return None

        print(f"[*] 找到百度网盘进程: PID={target_pid}")

        session = device.attach(target_pid)
        script = session.create_script(script_code)
        script.on('message', on_message)
        script.load()

        print("[*] 脚本已加载，等待执行完成...\n")

        # 等待执行完成
        time.sleep(10)

        print("\n[*] 测试完成!")

    except Exception as e:
        print(f"[-] 错误: {e}")
        import traceback
        traceback.print_exc()


def main():
    parser = argparse.ArgumentParser(description='测试不同的百度网盘登录方式')
    parser.add_argument('--login-method', type=int, choices=[1, 2, 3, 4], default=1,
                        help='登录方式 (1-4)，默认: 1')
    parser.add_argument('--account', type=int, default=0,
                        help='使用账号文件中的第几行账号（从1开始），默认: 0 (使用配置文件)')
    parser.add_argument('--all', action='store_true',
                        help='依次测试所有登录方式')

    args = parser.parse_args()

    # 获取凭据
    if args.account > 0:
        from baidu_config import load_account_from_file, ACCOUNT_FILE
        account, password, bduss, stoken = load_account_from_file(ACCOUNT_FILE, args.account)
        if not bduss:
            print(f"[-] 无法从第 {args.account} 行加载账号")
            return
        ptoken = PTOKEN if 'PTOKEN' in globals() else None
    else:
        bduss = BDUSS
        stoken = STOKEN
        ptoken = PTOKEN if 'PTOKEN' in globals() else None

    # 获取 UID
    uid = get_uid(bduss, stoken)
    if not uid:
        print("[-] 无法获取 UID")
        return

    print("=" * 60)
    print("百度网盘登录方式测试工具")
    print("=" * 60)

    if args.all:
        # 测试所有方式
        for method in [1, 2, 3, 4]:
            test_login_method(method, bduss, stoken, ptoken, uid)
            print("\n" + "=" * 60)
            time.sleep(2)  # 等待2秒再测试下一个
    else:
        # 测试指定方式
        test_login_method(args.login_method, bduss, stoken, ptoken, uid)


if __name__ == '__main__':
    main()
