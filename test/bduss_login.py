# -*- coding: utf-8 -*-
"""
百度网盘通过BDUSS登录的Frida脚本
直接调用 m1335_ 方法
"""

import frida
import sys
import time
import json
import os

# Frida JS 代码
FRIDA_SCRIPT = """
Java.perform(function() {
    console.log("[*] Frida script loaded");

    var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
    var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");

    // 枚举所有可用方法
    console.log("[*] Enumerating AccountUtils methods...");
    var methods = AccountUtils.class.getDeclaredMethods();
    console.log("[+] Total methods: " + methods.length);
    for (var i = 0; i < Math.min(50, methods.length); i++) {
        var method = methods[i];
        console.log("    [" + i + "] " + method.getName());
    }

    // 检查单例方法
    console.log("[*] Checking for singleton method...");
    console.log("    m1326_ type: " + typeof AccountUtils.m1326_);
    console.log("    m1326_ exists: " + (AccountUtils.m1326_ !== undefined));
    console.log("    m1326_ in class: " + (AccountUtils.m1326_ !== undefined));

    function loginWithBDUSS(bduss, stoken, ptoken, bduid, username) {
        try {
            console.log("[*] Getting AccountUtils singleton...");
            // 使用单例模式
            var accountUtils = AccountUtils.m1326_();
            console.log("[+] Got AccountUtils instance");

            console.log("[*] Creating AuthBean...");
            var authBean = AuthBean.$new();

            // AuthBean字段都是public的
            authBean.bduss = bduss;
            authBean.stoken = stoken;
            authBean.bduid = bduid;
            authBean.passportUname = username;

            console.log("[+] AuthBean fields set");
            console.log("    BDUSS: " + bduss.substring(0, 10) + "...");
            console.log("    stoken: " + stoken.substring(0, 10) + "...");
            console.log("    bduid: " + bduid);
            console.log("    username: " + username);

            // 使用单例实例调用登录方法
            console.log("[*] Calling AccountUtils.m1335_...");
            accountUtils.m1335_(authBean, true);

            // AuthBean 没有 ptoken 字段，需要单独设置
            // ptoken 存储在 AccountUtils 的私有字段 d 中
            // 通过反射设置 ptoken 字段
            if (ptoken) {
                console.log("[*] Setting ptoken field...");
                try {
                    // 获取 AccountUtils 类
                    var AccountUtilsClass = accountUtils.getClass();
                    // 获取 private 字段 d (ptoken)
                    var ptokenField = AccountUtilsClass.getDeclaredField("d");
                    ptokenField.setAccessible(true);
                    ptokenField.set(accountUtils, ptoken);
                    console.log("[+] ptoken field set: " + ptoken.substring(0, 10) + "...");
                } catch (e) {
                    console.log("[-] Failed to set ptoken field: " + e);
                }

                // 同时通过 SharedPreferences 保存 ptoken
                console.log("[*] Saving ptoken to SharedPreferences...");
                try {
                    var SharedPreferences = Java.use("android.content.SharedPreferences");
                    var Context = Java.use("android.content.Context");
                    var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

                    var app = BaseApplication.getInstance();
                    var prefs = app.getSharedPreferences("globalbaidunetdisk.ini", 0);
                    var editor = prefs.edit();
                    editor.putString("account_ptoken", ptoken);
                    editor.commit();
                    console.log("[+] ptoken saved to SharedPreferences");
                } catch (e) {
                    console.log("[-] Failed to save ptoken to SharedPreferences: " + e);
                }

                // 重新提交账户信息（包含 ptoken）
                console.log("[*] Committing account info with ptoken...");
                try {
                    // 调用私有方法 E() 来提交账户信息
                    var commitMethod = AccountUtilsClass.getDeclaredMethod("E");
                    commitMethod.setAccessible(true);
                    commitMethod.invoke(accountUtils);
                    console.log("[+] Account info committed with ptoken");
                } catch (e) {
                    console.log("[-] Failed to commit account info: " + e);
                }
            }

            console.log("[+] Login method called successfully!");
            console.log("[*] Broadcasting ACTION_LOGIN...");

            return { success: true };
        } catch (e) {
            console.log("[-] Error: " + e.stack);
            return { success: false, error: e.toString() };
        }
    }

    rpc.exports = {
        login: function(bduss, stoken, ptoken, bduid, username) {
            return loginWithBDUSS(bduss, stoken, ptoken, bduid, username);
        }
    };
});
"""


class Config:
    CONFIG_FILE = "config.json"

    @classmethod
    def load(cls):
        config_path = os.path.join(os.path.dirname(__file__), cls.CONFIG_FILE)
        if not os.path.exists(config_path):
            default_config = {
                "device": {"device_id": None, "type": "usb"},
                "app": {"package_name": "com.baidu.netdisk"},
                "accounts": []
            }
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=4, ensure_ascii=False)
            print(f"[!] 配置文件不存在，已创建默认配置: {config_path}")
            return None
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"[-] 配置文件加载失败: {e}")
            return None

    @classmethod
    def get_account(cls, account_name=None):
        config = cls.load()
        if not config:
            return None
        accounts = config.get("accounts", [])
        if not accounts:
            print("[!] 配置中没有账户信息")
            return None
        if account_name:
            for acc in accounts:
                if acc.get("name") == account_name:
                    return acc, config
            print(f"[-] 未找到账户: {account_name}")
            return None
        return accounts[0], config


class BaiduNetdiskLogin:
    def __init__(self, package_name, device_id=None, device_type="usb"):
        self.package_name = package_name
        self.device_id = device_id
        self.device_type = device_type
        self.device = None
        self.session = None
        self.script = None

    def connect(self):
        try:
            if self.device_id:
                self.device = frida.get_device(self.device_id)
                print(f"[*] Connected to device: {self.device_id}")
            elif self.device_type == "remote":
                self.device = frida.get_remote_device()
                print("[*] Connected to remote device")
            else:
                self.device = frida.get_usb_device(timeout=5)
                print("[*] Connected to USB device")
            print(f"[*] Device: {self.device.name} ({self.device.type})")
            return True
        except Exception as e:
            print(f"[-] Failed to connect: {e}")
            return False

    def attach(self):
        try:
            try:
                self.session = self.device.attach(self.package_name)
                print(f"[*] Attached to running process: {self.package_name}")
            except frida.ProcessNotFoundError:
                print(f"[*] Process not found, spawning: {self.package_name}")
                pid = self.device.spawn([self.package_name])
                self.session = self.device.attach(pid)
                self.device.resume(pid)
                print(f"[*] Process spawned: {pid}")
                time.sleep(3)
            self.script = self.session.create_script(FRIDA_SCRIPT)
            self.script.on('message', self.on_message)
            self.script.load()
            print("[*] Frida script loaded")
            return True
        except Exception as e:
            print(f"[-] Failed to attach: {e}")
            return False

    def on_message(self, message, data):
        if message['type'] == 'send':
            print(f"[JS] {message['payload']}")
        elif message['type'] == 'error':
            print(f"[JS Error] {message['stack']}")

    def login(self, bduss, stoken, ptoken, bduid, username):
        try:
            result = self.script.exports_sync.login(bduss, stoken, ptoken, bduid, username)
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def detach(self):
        if self.session:
            self.session.detach()


def main():
    print("""
    ╔═══════════════════════════════════════════════════════╗
    ║       百度网盘 BDUSS 登录工具 (Frida)                  ║
    ╚═══════════════════════════════════════════════════════╝
    """)

    account_name = sys.argv[1] if len(sys.argv) > 1 else None
    print("[*] 正在加载配置...")
    account, config = Config.get_account(account_name)

    if not account:
        print("\n[!] 请先在 config.json 中配置账户信息")
        sys.exit(1)

    app_config = config.get("app", {})
    package_name = app_config.get("package_name", "com.baidu.netdisk")

    device_config = config.get("device", {})
    device_id = device_config.get("device_id")
    device_type = device_config.get("type", "usb")

    acc_name = account.get("name", "默认账户")
    print(f"[*] 使用账户: {acc_name}")

    client = BaiduNetdiskLogin(package_name, device_id, device_type)

    print("\n" + "=" * 50)
    print("[1/3] 连接设备...")
    if not client.connect():
        sys.exit(1)

    print("\n[2/3] 附加到应用...")
    if not client.attach():
        sys.exit(1)

    bduss = account.get("bduss")
    stoken = account.get("stoken")
    ptoken = account.get("ptoken")
    bduid = account.get("bduid")
    username = account.get("username")

    required_fields = {"BDUSS": bduss, "stoken": stoken, "ptoken": ptoken, "bduid": bduid, "username": username}
    missing_fields = [name for name, value in required_fields.items() if not value]
    if missing_fields:
        print(f"[-] 配置中缺少必需参数: {', '.join(missing_fields)}")
        sys.exit(1)

    print("\n[3/3] 执行登录...")
    result = client.login(bduss, stoken, ptoken, bduid, username)

    print("\n" + "=" * 50)
    if result.get('success'):
        print("[+] 登录成功!")
    else:
        print("[-] 登录失败!")
        if result.get('error'):
            print(f"    错误: {result.get('error')}")
    print("=" * 50)

    print("\n[!] 请在百度网盘应用中检查登录状态")

    client.detach()


if __name__ == "__main__":
    main()
