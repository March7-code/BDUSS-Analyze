# -*- coding: utf-8 -*-
"""
百度网盘直接存储修改登录工具
通过直接修改 SharedPreferences 和数据库来设置登录状态

比 Frida 更稳妥，不依赖方法名
"""

import os
import sys
import json
import subprocess
import shutil


class Config:
    CONFIG_FILE = "config.json"

    @classmethod
    def load(cls):
        config_path = os.path.join(os.path.dirname(__file__), cls.CONFIG_FILE)
        if not os.path.exists(config_path):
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
            return None
        if account_name:
            for acc in accounts:
                if acc.get("name") == account_name:
                    return acc
        return accounts[0]


class DeviceManager:
    """ADB 设备管理"""

    def __init__(self, device_id=None):
        self.device_id = device_id
        self.device_arg = [ "-s", device_id ] if device_id else []

    def run_adb(self, cmd):
        """执行 adb 命令"""
        if os.name == 'nt':
            # Windows: 构建命令字符串
            device_part = f"-s {self.device_id}" if self.device_id else ""
            cmd_str = f"adb {device_part} {' '.join(cmd)}"
            result = subprocess.run(
                cmd_str,
                shell=True,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
        else:
            # Linux/Mac
            full_cmd = ["adb"] + self.device_arg + cmd
            result = subprocess.run(full_cmd, capture_output=True, text=True)
        return result.stdout.strip(), result.stderr.strip(), result.returncode

    def check_connection(self):
        """检查设备连接"""
        out, err, code = self.run_adb(["devices"])
        if code != 0:
            return False
        lines = out.split('\n')
        return len(lines) > 1

    def push_file(self, local_path, remote_path):
        """推送文件到设备"""
        out, err, code = self.run_adb(["push", local_path, remote_path])
        return code == 0

    def pull_file(self, remote_path, local_path):
        """从设备拉取文件"""
        out, err, code = self.run_adb(["pull", remote_path, local_path])
        return code == 0

    def shell(self, cmd):
        """执行 adb shell 命令"""
        full_cmd = ["shell"] + cmd
        return self.run_adb(full_cmd)

    def shell_as_root(self, cmd):
        """以 root 权限执行命令"""
        out, err, code = self.shell(["su", "-c", " ".join(cmd)])
        return out, err, code


class BaiduNetdiskDirectLogin:
    """百度网盘直接存储登录"""

    PACKAGE = "com.baidu.netdisk"
    PREFS_DIR = f"/data/data/{PACKAGE}/shared_prefs"
    PREFS_FILE = f"{PREFS_DIR}/globalbaidunetdisk.ini"
    DB_DIR = f"/data/data/{PACKAGE}/databases"

    def __init__(self, device_id=None):
        self.device = DeviceManager(device_id)
        self.temp_dir = os.path.join(os.path.dirname(__file__), "temp")
        if not os.path.exists(self.temp_dir):
            os.makedirs(self.temp_dir)

    def check_root(self):
        """检查设备是否有 root 权限"""
        out, err, code = self.device.shell(["which", "su"])
        if code != 0 or not out:
            print("[-] 设备没有 root 权限")
            print("[!] 此工具需要 root 权限来修改应用数据")
            return False
        print("[+] 设备已 root")
        return True

    def stop_app(self):
        """停止百度网盘应用"""
        print("[*] 停止百度网盘应用...")
        self.device.shell(["am", "force-stop", self.PACKAGE])
        import time
        time.sleep(1)
        print("[+] 应用已停止")

    def start_app(self):
        """启动百度网盘应用"""
        print("[*] 启动百度网盘应用...")
        self.device.shell(["am", "start", "-n", f"{self.PACKAGE}/.activity.MainActivity"])
        print("[+] 应用已启动")

    def modify_shared_prefs(self, bduss, stoken, ptoken, bduid, username):
        """修改 SharedPreferences 文件"""
        print("[*] 修改 SharedPreferences...")

        # 本地临时文件
        local_prefs = os.path.join(self.temp_dir, "globalbaidunetdisk.ini.xml")

        # 生成 XML 内容
        xml_content = f'''<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="account_bduss">{bduss}</string>
    <string name="account_name">{username}</string>
    <string name="account_uid">{bduid}</string>
    <string name="account_ptoken">{ptoken}</string>
    <string name="account_stoken">{stoken}</string>
    <string name="account_auth"></string>
    <string name="account_weakpass"></string>
    <string name="account_os_type"></string>
    <string name="account_os_sex"></string>
    <string name="account_os_headurl"></string>
    <string name="account_os_is_binded"></string>
    <string name="account_os_username"></string>
    <string name="account_type"></string>
    <string name="frist_login"></string>
</map>
'''

        # 写入临时文件
        with open(local_prefs, 'w', encoding='utf-8') as f:
            f.write(xml_content)

        # 推送到设备
        remote_temp = "/sdcard/globalbaidunetdisk.ini.xml"
        self.device.push_file(local_prefs, remote_temp)

        # 以 root 权限复制到目标位置
        out, err, code = self.device.shell_as_root([
            "cp", remote_temp, self.PREFS_FILE
        ])
        if code != 0:
            print(f"[-] 复制文件失败: {err}")
            return False

        # 设置正确的权限
        self.device.shell_as_root([
            "chmod", "660", self.PREFS_FILE
        ])
        self.device.shell_as_root([
            "chown", "com.baidu.netdisk:com.baidu.netdisk", self.PREFS_FILE
        ])

        # 清理临时文件
        self.device.shell(["rm", remote_temp])

        print("[+] SharedPreferences 已修改")
        return True

    def modify_database(self, bduss, stoken, ptoken, bduid, username):
        """修改账户数据库"""
        print("[*] 修改账户数据库...")

        # 使用 sqlite3 直接执行 SQL
        sql_commands = f'''
DELETE FROM account WHERE account_uid='{bduid}';
INSERT INTO account (account_uid, account_name, account_bduss, account_ptoken, account_stoken, account_auth, is_current_login)
VALUES ('{bduid}', '{username}', '{bduss}', '{ptoken}', '{stoken}', '', 1);
'''

        # 写入 SQL 文件
        sql_file = os.path.join(self.temp_dir, "update_account.sql")
        with open(sql_file, 'w', encoding='utf-8') as f:
            f.write(sql_commands)

        # 推送到设备
        remote_sql = "/sdcard/update_account.sql"
        self.device.push_file(sql_file, remote_sql)

        # 执行 SQL
        db_path = f"{self.DB_DIR}/yidisk.db"
        out, err, code = self.device.shell_as_root([
            "sqlite3", db_path, "<", remote_sql
        ])

        # 清理
        self.device.shell(["rm", remote_sql])

        print("[+] 数据库已修改")
        return True

    def login(self, bduss, stoken, ptoken, bduid, username):
        """执行登录"""
        print("\n" + "=" * 50)
        print("百度网盘直接存储登录工具")
        print("=" * 50)

        # 1. 停止应用
        self.stop_app()

        # 2. 修改 SharedPreferences
        if not self.modify_shared_prefs(bduss, stoken, ptoken, bduid, username):
            print("[-] 修改 SharedPreferences 失败")
            return False

        # 3. 修改数据库
        if not self.modify_database(bduss, stoken, ptoken, bduid, username):
            print("[-] 修改数据库失败")
            return False

        print("\n[+] 登录信息已写入!")

        # 4. 启动应用
        self.start_app()

        print("\n[!] 请在百度网盘应用中检查登录状态")
        print("=" * 50)

        return True


def main():
    print("""
    ╔═══════════════════════════════════════════════════════╗
    ║       百度网盘直接存储登录工具                          ║
    ╚═══════════════════════════════════════════════════════╝
    """)

    account_name = sys.argv[1] if len(sys.argv) > 1 else None
    print("[*] 正在加载配置...")
    account = Config.get_account(account_name)

    if not account:
        print("\n[!] 请先在 config.json 中配置账户信息")
        sys.exit(1)

    acc_name = account.get("name", "默认账户")
    print(f"[*] 使用账户: {acc_name}")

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

    device_id = Config.load().get("device", {}).get("device_id")
    client = BaiduNetdiskDirectLogin(device_id)

    print("\n[1/3] 检查设备连接...")
    if not client.device.check_connection():
        print("[-] 无法连接到设备")
        sys.exit(1)
    print("[+] 设备已连接")

    print("\n[2/3] 检查 root 权限...")
    if not client.check_root():
        sys.exit(1)

    print("\n[3/3] 执行登录...")
    client.login(bduss, stoken, ptoken, bduid, username)


if __name__ == "__main__":
    main()
