# -*- coding: utf-8 -*-
"""
百度网盘 Frida 脚本运行器

功能：
1. 枚举方法 - 查找混淆后的方法名
2. 执行登录 - 通过 BDUSS 登录
3. 检查状态 - 查看当前登录状态
"""

import frida
import sys
import os
import json


class BaiduNetdiskFrida:
    """百度网盘 Frida 操作类"""

    def __init__(self, package="com.baidu.netdisk", device_id=None):
        self.package = package
        self.device_id = device_id
        self.device = None
        self.session = None
        self.script = None

    def connect(self):
        """连接设备"""
        try:
            if self.device_id:
                self.device = frida.get_device(self.device_id)
            else:
                self.device = frida.get_usb_device(timeout=5)
            print(f"[+] 已连接设备: {self.device.name}")
            return True
        except Exception as e:
            print(f"[-] 连接设备失败: {e}")
            return False

    def attach(self, spawn=False):
        """附加到应用"""
        try:
            if spawn or not self._is_app_running():
                print(f"[*] 启动应用: {self.package}")
                pid = self.device.spawn([self.package])
                self.session = self.device.attach(pid)
                self.device.resume(pid)
                print(f"[+] 应用已启动 (PID: {pid})")
            else:
                self.session = self.device.attach(self.package)
                print(f"[+] 已附加到运行中的应用")
            return True
        except Exception as e:
            print(f"[-] 附加失败: {e}")
            return False

    def _is_app_running(self):
        """检查应用是否运行"""
        try:
            self.device.attach(self.package)
            return True
        except frida.ProcessNotFoundError:
            return False

    def load_script(self, script_file):
        """加载 Frida 脚本"""
        script_path = os.path.join(os.path.dirname(__file__), "frida", script_file)

        if not os.path.exists(script_path):
            print(f"[-] 脚本不存在: {script_path}")
            return False

        with open(script_path, 'r', encoding='utf-8') as f:
            script_code = f.read()

        def on_message(message, data):
            if message['type'] == 'send':
                print(f"[JS] {message['payload']}")
            elif message['type'] == 'error':
                print(f"[JS Error] {message['stack']}")

        self.script = self.session.create_script(script_code)
        self.script.on('message', on_message)
        self.script.load()
        print(f"[+] 脚本已加载: {script_file}")
        return True

    def call_rpc(self, method_name, *args):
        """调用 RPC 方法"""
        if not self.script:
            print("[-] 请先加载脚本")
            return None

        try:
            return getattr(self.script.exports, method_name)(*args)
        except Exception as e:
            print(f"[-] RPC 调用失败: {e}")
            return None

    def detach(self):
        """断开连接"""
        if self.session:
            self.session.detach()
            print("[+] 已断开连接")


def enum_methods(package="com.baidu.netdisk", device_id=None):
    """枚举方法"""
    client = BaiduNetdiskFrida(package, device_id)

    if not client.connect():
        return

    if not client.attach():
        return

    client.load_script("enum_methods.js")

    print("\n[!] 按 Ctrl+C 退出...")
    try:
        sys.stdin.read()
    except KeyboardInterrupt:
        pass

    client.detach()


def do_login(account_file="config.json", device_id=None):
    """执行登录"""
    # 读取配置
    config_path = os.path.join(os.path.dirname(__file__), account_file)
    if not os.path.exists(config_path):
        print(f"[-] 配置文件不存在: {config_path}")
        return

    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    accounts = config.get("accounts", [])
    if not accounts:
        print("[-] 配置中没有账户")
        return

    account = accounts[0]
    package = config.get("app", {}).get("package_name", "com.baidu.netdisk")

    # 获取登录参数
    bduss = account.get("bduss")
    stoken = account.get("stoken")
    ptoken = account.get("ptoken")
    bduid = account.get("bduid")
    username = account.get("username")

    required = {"bduss": bduss, "stoken": stoken, "bduid": bduid, "username": username}
    missing = [k for k, v in required.items() if not v]
    if missing:
        print(f"[-] 缺少参数: {', '.join(missing)}")
        return

    # 执行登录
    client = BaiduNetdiskFrida(package, device_id)

    if not client.connect():
        return

    if not client.attach(spawn=True):
        return

    client.load_script("login.js")

    print("\n[*] 执行登录...")
    result = client.call_rpc("login", bduss, stoken, ptoken, bduid, username)

    if result:
        if result.get("success"):
            print("\n[+] 登录成功!")
        else:
            print(f"\n[-] 登录失败: {result.get('error')}")

    client.detach()


def check_status(package="com.baidu.netdisk", device_id=None):
    """检查登录状态"""
    client = BaiduNetdiskFrida(package, device_id)

    if not client.connect():
        return

    if not client.attach():
        return

    client.load_script("login.js")

    print("\n[*] 检查登录状态...")
    result = client.call_rpc("checkStatus")

    if result:
        if result.get("success"):
            if result.get("isLoggedIn"):
                print("\n[+] 当前已登录")
                print(f"    用户名: {result.get('username')}")
                print(f"    昵称: {result.get('nickname')}")
            else:
                print("\n[-] 当前未登录")
        else:
            print(f"\n[-] 检查失败: {result.get('error')}")

    client.detach()


def do_logout(package="com.baidu.netdisk", device_id=None):
    """登出"""
    client = BaiduNetdiskFrida(package, device_id)

    if not client.connect():
        return

    if not client.attach():
        return

    client.load_script("login.js")

    print("\n[*] 执行登出...")
    result = client.call_rpc("logout")

    if result:
        if result.get("success"):
            print("\n[+] 登出成功")
        else:
            print(f"\n[-] 登出失败: {result.get('error')}")

    client.detach()


def print_usage():
    """打印用法"""
    print("""
百度网盘 Frida 脚本运行器

用法:
    python frida_runner.py <命令> [参数]

命令:
    enum            枚举 AccountUtils 类的所有方法
    login           执行 BDUSS 登录
    status          检查登录状态
    logout          登出

示例:
    python frida_runner.py enum
    python frida_runner.py login
    python frida_runner.py status
    python frida_runner.py logout

配置文件:
    config.json     存储账户信息 (bduss, stoken, ptoken 等)

Frida 脚本目录:
    frida/
        ├── enum_methods.js    方法枚举脚本
        └── login.js           登录脚本
    """)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    command = sys.argv[1].lower()
    device_id = sys.argv[2] if len(sys.argv) > 2 else None

    if command == "enum":
        enum_methods(device_id=device_id)
    elif command == "login":
        do_login(device_id=device_id)
    elif command == "status":
        check_status(device_id=device_id)
    elif command == "logout":
        do_logout(device_id=device_id)
    else:
        print(f"[-] 未知命令: {command}")
        print_usage()
        sys.exit(1)
