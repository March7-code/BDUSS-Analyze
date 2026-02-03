# -*- coding: utf-8 -*-
"""
百度网盘通讯录查询 API 模块
"""

import json
import base64
import time
import urllib.parse
import hashlib
import random
import re
import socket
import requests
from typing import Dict, List, Optional

# Frida RPC 支持
try:
    import frida
    FRIDA_AVAILABLE = True
except ImportError:
    FRIDA_AVAILABLE = False

# RC4 密钥（固定）
RC4_KEY = "7FED2719FC7E4D5602FB1D9D11AFA01B"


class BaiduRC4:
    """百度 RC4 加密/解密"""

    def __init__(self, key: str):
        self.key = key

    def crypt(self, data: bytes) -> bytes:
        """RC4 加密/解密"""
        S = list(range(256))
        key_bytes = [ord(self.key[i % len(self.key)]) for i in range(256)]

        j = 0
        for i in range(256):
            j = ((j + S[i]) + key_bytes[i]) % 256
            S[i], S[j] = S[j], S[i]

        result = bytearray()
        i = j = 0
        for byte in data:
            i = (i + 1) % 256
            j = (S[i] + j) % 256
            S[i], S[j] = S[j], S[i]
            val = S[(S[i] + (S[j] % 256)) % 256]
            result.append(byte ^ val)

        return bytes(result)

    def encrypt(self, data: str) -> bytes:
        return self.crypt(data.encode('utf-8'))

    def decrypt(self, data: bytes) -> str:
        return self.crypt(data).decode('utf-8')


class BaiduRandGenerator:
    """Frida RPC Rand 生成器"""

    def __init__(self):
        self.device = None
        self.session = None
        self.script = None
        self.connected = False

    def connect(self):
        """连接到 Frida 和百度网盘进程"""
        if not FRIDA_AVAILABLE:
            return False

        try:
            self.device = frida.get_usb_device(timeout=5)

            # 查找主进程
            target_pid = None
            for proc in self.device.enumerate_processes():
                if proc.name == "百度网盘" or proc.name == "com.baidu.netdisk":
                    target_pid = proc.pid
                    break

            if not target_pid:
                print("[-] 未找到百度网盘进程")
                return False

            self.session = self.device.attach(target_pid)

            # 加�� RPC 脚本 (v3 - 完整登录流程 + PANPSC 获取)
            rpc_script = """
            /* VERSION: 2025-01-02-v3 - 完整登录流程 */
            Java.perform(function() {
                var URLHandler = Java.use("com.baidu.netdisk.security.URLHandler");
                var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
                var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
                var ActivityThread = Java.use("android.app.ActivityThread");
                var currentApplication = ActivityThread.currentApplication();
                var handlerInstance = URLHandler.$new();

                rpc.exports = {
                    generateRand: function(url, bduss, uid) {
                        try {
                            var result = handlerInstance.handlerURL(currentApplication, url, bduss, uid);
                            var randMatch = result.match(/[?&]rand=([a-f0-9]{40})/i);
                            if (randMatch) {
                                return { success: true, rand: randMatch[1] };
                            }
                            return { success: false, error: "no rand" };
                        } catch (e) {
                            return { success: false, error: e.toString() };
                        }
                    },
                    getAccountInfo: function() {
                        try {
                            var utils = AccountUtils.ln();
                            return {
                                success: true,
                                bduss: utils.getBduss(),
                                stoken: utils.getStoken(),
                                uid: utils.getUid(),
                                isLogin: utils.isLogin()
                            };
                        } catch (e) {
                            return { success: false, error: e.toString() };
                        }
                    },
                    doLogin: function(bduss, stoken, uid) {
                        try {
                            var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
                            var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
                            var VipServiceInfo = Java.use("com.baidu.netdisk.account.VipServiceInfo");

                            var context = ActivityThread.currentApplication();
                            var sapiContext = SapiContext.getInstance(context);

                            // 创建 SapiAccount 对象
                            var account = SapiAccount.$new();
                            account.bduss.value = bduss;
                            account.stoken.value = stoken;
                            account.uid.value = uid;
                            var username = "user_" + uid.substring(uid.length - 4);
                            account.username.value = username;
                            account.displayname.value = "User";

                            // 保存到 SapiContext
                            sapiContext.setCurrentAccount(account);

                            // 使用 Java 反射设置 AccountUtils 的私有字段
                            // 注意：使用直接字符串，不包装 JString，与 test_native_login.py 保持一致
                            var utils = AccountUtils.ln();

                            var bdussField = utils.class.getDeclaredField("mBduss");
                            bdussField.setAccessible(true);
                            bdussField.set(utils, bduss);

                            var uidField = utils.class.getDeclaredField("mUid");
                            uidField.setAccessible(true);
                            uidField.set(utils, uid);

                            var stokenField = utils.class.getDeclaredField("stoken");
                            stokenField.setAccessible(true);
                            stokenField.set(utils, stoken);

                            var usernameField = utils.class.getDeclaredField("mUsername");
                            usernameField.setAccessible(true);
                            usernameField.set(utils, username);

                            // 验证登录状态
                            var isLogin = utils.isLogin();

                            // 如果登录成功，触发 PANPSC 获取（异步，需要稍后通过 getPanscValue 获取）
                            if (isLogin) {
                                try {
                                    var vipInfo = VipServiceInfo.$new(context);
                                    vipInfo.lS();  // 触发异步网络请求获取 PANPSC
                                } catch(e) {
                                    // 忽略 PANPSC 获取错误
                                }
                            }

                            return {
                                success: true,
                                isLogin: isLogin,
                                bduss: utils.getBduss(),
                                uid: utils.getUid(),
                                username: utils.getUserName()
                            };
                        } catch (e) {
                            return { success: false, error: e.toString() };
                        }
                    },
                    getPanscValue: function() {
                        try {
                            var prefs = Java.use("com.baidu.netdisk.kernel.architecture.config.____").yB();
                            var pansc = prefs.getString("PANPSC_KEY", null);
                            return { success: true, pansc: pansc };
                        } catch (e) {
                            return { success: false, error: e.toString() };
                        }
                    },
                    checkCookiePansc: function() {
                        try {
                            var CookieHelper = Java.use("com.baidu.netdisk.base.network.f");
                            var cookieStr = CookieHelper.eb("");
                            var hasPansc = cookieStr.indexOf("PANPSC") >= 0;
                            return { success: true, hasPansc: hasPansc, cookie: cookieStr };
                        } catch (e) {
                            return { success: false, error: e.toString() };
                        }
                    }
                };
            });
            """
            self.script = self.session.create_script(rpc_script)
            self.script.load()
            self.connected = True
            return True

        except Exception as e:
            print(f"[-] Frida 连接失败: {e}")
            return False

    def generate_rand(self, url, bduss, uid):
        """生成 rand"""
        if not self.connected:
            if not self.connect():
                return None

        try:
            result = self.script.exports_sync.generate_rand(url, bduss, uid)
            if result['success']:
                return result['rand']
        except Exception as e:
            print(f"[-] RPC 调用失败: {e}")
        return None

    def get_account_info(self):
        """从应用获取账户信息 (BDUSS, STOKEN, uid)"""
        if not self.connected:
            if not self.connect():
                return None

        try:
            result = self.script.exports_sync.get_account_info()
            if result['success']:
                return {
                    'bduss': result.get('bduss', ''),
                    'stoken': result.get('stoken', ''),
                    'uid': result.get('uid', ''),
                    'isLogin': result.get('isLogin', False)
                }
        except Exception as e:
            print(f"[-] RPC get_account_info 调用失败: {e}")
        return None

    def set_login_state(self, bduss: str, stoken: str, uid: str) -> Optional[Dict]:
        """设置应用登录状态（会触发网络请求获取 PANPSC）"""
        if not self.connected:
            if not self.connect():
                return None

        try:
            # setLoginState → set_login_state
            result = self.script.exports_sync.set_login_state(bduss, stoken, uid)
            print(f"    [*] RPC 返回: {result}")
            if result and result.get('success'):
                return {
                    'isLogin': result.get('isLogin', False),
                    'bduss': result.get('bduss', ''),
                    'uid': result.get('uid', '')
                }
            return result
        except Exception as e:
            print(f"[-] RPC set_login_state 调用失败: {e}")
            import traceback
            traceback.print_exc()
        return None

    def do_login(self, bduss: str, stoken: str, uid: str) -> Optional[Dict]:
        """
        模拟正常登录流程
        1. 创建 SapiAccount 对象
        2. 调用 SapiContext.setCurrentAccount()
        3. 使用反射设置 AccountUtils 字段
        4. 触发 PANPSC 获取并等待完成
        """
        if not self.connected:
            if not self.connect():
                return None

        try:
            # doLogin → do_login
            result = self.script.exports_sync.do_login(bduss, stoken, uid)
            if result is None:
                print("    [-] RPC 返回 None")
                return None
            if result.get('success'):
                return {
                    'success': result.get('success', False),
                    'isLogin': result.get('isLogin', False),
                    'bduss': result.get('bduss', ''),
                    'uid': result.get('uid', ''),
                    'username': result.get('username', ''),
                    'error': result.get('error', '')
                }
            # 返回原始结果以便调试
            return result
        except Exception as e:
            print(f"    [-] RPC do_login 调用失败: {e}")
            import traceback
            traceback.print_exc()
        return None

    def verify_login(self) -> bool:
        """通过网络请求验证登录状态"""
        try:
            bdstoken = self._get_bdstoken()
            url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}"
            headers = {
                'Cookie': f'BDUSS={self.bduss}; STOKEN={self.stoken}',
                'User-Agent': 'netdisk;9.6.8;22041216C;android-android;12;JSbridge4.0.0'
            }
            response = requests.get(url, headers=headers, timeout=10)
            if response.text:
                data = json.loads(response.text)
                errno = data.get('errno', -1)
                if errno == 0:
                    print(f"    [+] 登录验证成功")
                    # 更新用户信息
                    if 'userinfo' in data:
                        userinfo = data['userinfo']
                        if 'username' in userinfo:
                            print(f"    [*] 用户名: {userinfo['username']}")
                    return True
                else:
                    print(f"    [-] 登录验证失败: errno={errno}, {data.get('errmsg', '')}")
                    return False
        except Exception as e:
            print(f"    [-] 登录验证异常: {e}")
        return False

    def get_pansc(self) -> Optional[str]:
        """从应用 SharedPreferences 获取 PANPSC"""
        if not self.connected:
            if not self.connect():
                return None

        try:
            # getPanscValue → get_pansc_value
            result = self.script.exports_sync.get_pansc_value()
            if result['success']:
                return result.get('pansc', '')
        except Exception as e:
            print(f"[-] RPC get_pansc_value 调用失败: {e}")
        return None


def extract_credentials_from_app() -> Optional[Dict]:
    """
    从已登录的百度网盘应用中提取 BDUSS 和 STOKEN

    Returns:
        凭据字典 {'bduss': str, 'stoken': str, 'uid': str} 或 None
    """
    if not FRIDA_AVAILABLE:
        print("[-] Frida 不可用，无法从应用提取凭据")
        return None

    try:
        device = frida.get_usb_device(timeout=5)

        # 查找主进程
        target_pid = None
        for proc in device.enumerate_processes():
            if proc.name == "百度网盘" or proc.name == "com.baidu.netdisk":
                target_pid = proc.pid
                break

        if not target_pid:
            print("[-] 未找到百度网盘进程，请确保应用正在运行")
            return None

        session = device.attach(target_pid)

        # 脚本：从 SharedPreferences 中读取保存的凭据
        script = """
        Java.perform(function() {
            try {
                // 尝试从 SharedPreferences 读取
                var ______ = Java.use('com.baidu.netdisk.kernel.architecture.config.____');
                var prefs = ______.yB();

                // 获取各种可能的 key
                var bduss = prefs.getString('account_bduss', null);
                var stoken = prefs.getString('account_stoken', null);
                var uid = prefs.getString('account_uid', null);

                send({
                    type: 'prefs',
                    bduss: bduss,
                    stoken: stoken,
                    uid: uid,
                    hasData: bduss != null || stoken != null
                });
            } catch(e) {
                send({type: 'error', message: e.toString()});
            }
        });
        """

        result = {}

        def on_message(message, data):
            nonlocal result
            if message['type'] == 'send':
                result = message['payload']
            elif message['type'] == 'error':
                print(f"[-] Frida 错误: {message}")

        rpc_script = session.create_script(script)
        rpc_script.on('message', on_message)
        rpc_script.load()

        import time
        time.sleep(2)

        session.detach()

        if result.get('hasData') and result.get('bduss'):
            return {
                'bduss': result['bduss'],
                'stoken': result['stoken'] or '',
                'uid': result['uid'] or ''
            }
        else:
            print("[-] 应用中没有找到登录凭据，请先在应用中登录")
            return None

    except Exception as e:
        print(f"[-] 从应用提取凭据失败: {e}")
        return None


def validate_bduss(bduss: str, stoken: str) -> Dict:
    """
    验证 BDUSS 和 STOKEN 是否有效

    Args:
        bduss: 百度 BDUSS
        stoken: 百度 STOKEN

    Returns:
        验证结果字典: {
            'valid': bool,
            'errno': int,
            'errmsg': str,
            'message': str
        }
    """
    try:
        bdstoken = hashlib.md5(bduss.encode('utf-8')).hexdigest()
        url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}"
        headers = {
            'Cookie': f'BDUSS={bduss}; STOKEN={stoken}',
            'User-Agent': 'netdisk;9.6.8;PC'
        }
        response = requests.get(url, headers=headers, timeout=10)

        if response.text:
            data = json.loads(response.text)
            errno = data.get('errno', -1)
            errmsg = data.get('errmsg', '')

            if errno == 0:
                return {
                    'valid': True,
                    'errno': 0,
                    'errmsg': '',
                    'message': 'BDUSS 验证成功'
                }
            elif errno == -6:
                return {
                    'valid': False,
                    'errno': -6,
                    'errmsg': errmsg,
                    'message': f'BDUSS 无效或已过期 (errno={errno})'
                }
            else:
                return {
                    'valid': False,
                    'errno': errno,
                    'errmsg': errmsg,
                    'message': f'BDUSS 验证失败: {errmsg} (errno={errno})'
                }
    except Exception as e:
        return {
            'valid': False,
            'errno': -999,
            'errmsg': str(e),
            'message': f'BDUSS 验证异常: {e}'
        }

    return {
        'valid': False,
        'errno': -1,
        'errmsg': 'Unknown error',
        'message': 'BDUSS 验证失败'
    }


class BaiduContactsAPI:
    """百度网盘通讯录 API"""

    def __init__(self, bduss: str, stoken: str, cuid: Optional[str] = None,
                 devuid: Optional[str] = None, firstlaunchtime: Optional[str] = None,
                 pansc: Optional[str] = None, bdpp_ndid: Optional[str] = None,
                 bdpp_gid: Optional[str] = None, use_frida: bool = True, auto_login: bool = True,
                 validate_creds: bool = True, debug: bool = False):
        """
        初始化 API

        Args:
            bduss: 百度 BDUSS (必需)
            stoken: 百度 STOKEN (必需)
            cuid: 设备 CUID (可选)
            devuid: 设备 DEVUID (可选)
            firstlaunchtime: 首次启动时间 (可选)
            pansc: PANPSC Cookie值 (可选，为空时自动登录获取)
            bdpp_ndid: BDPP_NDID Cookie值 (可选)
            bdpp_gid: BDPP_GID Cookie值 (可选)
            use_frida: 是否使用 Frida RPC 生成 rand (默认 True)
            auto_login: 是否自动登录获取 PANPSC (默认 True)
            validate_creds: 是否验证 BDUSS/STOKEN 有效性 (默认 True)
            debug: 是否打印调试信息 (默认 False)
        """
        self.debug = debug
        # 验证 BDUSS 有效性
        if validate_creds:
            print("[*] 验证 BDUSS/STOKEN 有效性...")
            result = validate_bduss(bduss, stoken)
            if not result['valid']:
                print(f"[-] {result['message']}")
                print("[!] 请检查 baidu_config.py 中的 BDUSS 和 STOKEN 配置")
                print("[!] 提示: 在百度网盘应用中登录后，可以通过抓包获取最新的 BDUSS 和 STOKEN")
                if result['errno'] == -6:
                    print("[!] 错误: BDUSS 无效或已过期")
                    if FRIDA_AVAILABLE:
                        print("[!] 提示: 你可以调用 extract_credentials_from_app() 从应用中提取有效凭据")
                raise ValueError(f"BDUSS 验证失败: {result['errmsg']}")
            else:
                print(f"[+] {result['message']}")

        self.bduss = bduss
        self.stoken = stoken
        self.cuid = cuid or None
        self.devuid = devuid or None
        self.firstlaunchtime = firstlaunchtime or None
        self.pansc = pansc or None
        self.bdpp_ndid = bdpp_ndid or None
        self.bdpp_gid = bdpp_gid or None
        self.rc4 = BaiduRC4(RC4_KEY)

        # Frida RPC 生成器
        self.rand_generator = None
        self.use_frida = use_frida and FRIDA_AVAILABLE
        if self.use_frida:
            self.rand_generator = BaiduRandGenerator()
            print("[*] 尝试连接 Frida...")
            if self.rand_generator.connect():
                print("[+] Frida RPC 已启用，将使用正确的 rand 算法")
            else:
                print("[-] Frida 连接失败，将使用备用算法")
                self.use_frida = False

        # uid 将在登录时获取
        self.uid = None

        # 默认请求头
        self.headers = {
            'User-Agent': 'netdisk;9.6.8;22041216C;android-android;12;JSbridge4.0.0',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
            'Host': 'pan.baidu.com',
            'Connection': 'Keep-Alive',
        }

        # 自动登录获取 PANPSC（如果未提供且启用自动登录）
        if auto_login and not self.pansc:
            result = self.login()
            if not result['success']:
                print(f"[!] 自动登录失败，但将继续尝试: {result.get('message')}")

    def _get_bdstoken(self) -> str:
        """从BDUSS生成bdstoken (MD5)"""
        return hashlib.md5(self.bduss.encode('utf-8')).hexdigest()

    def _get_logid(self) -> str:
        """生成logid参数 (Base64编码的"时间戳,IP,随机数")"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except:
            local_ip = "127.0.0.1"

        logid_str = f"{int(time.time()*1000)},{local_ip},{random.randint(0, 999999)}"
        return base64.b64encode(logid_str.encode('utf-8')).decode('utf-8')

    def _get_rand(self, url: str, timestamp: str) -> str:
        """生成rand参数"""
        # 尝试使用 Frida RPC
        if self.use_frida and self.rand_generator:
            rand = self.rand_generator.generate_rand(url, self.bduss, self.uid)
            if rand:
                return rand

        # 备用算法（可能不正确）
        uid = self.uid if self.uid else "1314532669"
        sk_decrypted = "ebrcUYiuxaZv2XGu7KIYKxUrqfnOfpDF"
        sha1_bduss = hashlib.sha1(self.bduss.encode('utf-8')).hexdigest()
        devuid = self.devuid if self.devuid else "000000000000000"
        rand_input = sha1_bduss + uid + sk_decrypted + timestamp + devuid
        return hashlib.sha1(rand_input.encode('utf-8')).hexdigest()

    def _encrypt_phones(self, phones: Dict[str, str]) -> str:
        """加密手机号列表"""
        json_str = json.dumps(phones, separators=(',', ':'))
        encrypted_data = self.rc4.encrypt(json_str)
        return base64.b64encode(encrypted_data).decode('utf-8')

    def _decrypt_response(self, response_text: str) -> Dict:
        """解密响应"""
        response_text = response_text.strip()
        if response_text.startswith('{'):
            return json.loads(response_text)
        encrypted_data = base64.b64decode(response_text)
        decrypted_data = self.rc4.decrypt(encrypted_data)
        return json.loads(decrypted_data)

    def login(self) -> Dict:
        """
        模拟正常登录流程

        流程：
        1. 获取 uid（通过 API）
        2. 创建 SapiAccount 对象并设置 BDUSS/STOKEN/uid
        3. 调用 SapiContext.setCurrentAccount() 保存到 SharedPreferences
        4. 使用 Java 反射设置 AccountUtils 的私有字段
        5. (可选) 通过网络请求获取 PANPSC

        注意：这会修改应用的登录状态，如果需要使用多个账号，
        每次切换时都需要重新调用 login()

        Returns:
            登录结果字典: {
                'success': bool,
                'pansc': str,
                'message': str,
                'uid': str
            }
        """
        print("[*] 正在模拟正常登录流程...")

        # 获取 uid（通过 API）
        if not self.uid and self.bduss and self.stoken:
            print("[*] 通过 API 获取 uid...")
            uid = self._get_uid_via_api()
            if uid:
                self.uid = uid
                print(f"    [+] 获取到 uid: {self.uid}")
            else:
                return {
                    'success': False,
                    'pansc': '',
                    'message': '无法获取 uid，请确保 BDUSS/STOKEN 有效',
                    'uid': ''
                }

        # 设置应用登录状态（使用新的登录流程）
        if self.use_frida and self.rand_generator and self.bduss and self.stoken and self.uid:
            print("[*] 在应用中设置登录状态...")
            print("    [*] 步骤1: 创建 SapiAccount 对象")
            print("    [*] 步骤2: 调用 SapiContext.setCurrentAccount()")
            print("    [*] 步骤3: 使用反射设置 AccountUtils 字段")

            result = self.rand_generator.do_login(self.bduss, self.stoken, self.uid)

            if result and result.get('success') and result.get('isLogin'):
                print(f"    [+] 登录成功！isLogin={result.get('isLogin')}")
                if result.get('username'):
                    print(f"    [*] 用户名: {result.get('username')}")
                if result.get('uid'):
                    print(f"    [*] UID: {result.get('uid')}")

                # lS() 是异步的，等待 PANPSC 获取完成（与 test_native_login.py 的 setTimeout 5000ms 相同）
                if not self.pansc:
                    print("[*] 等待 PANPSC 异步获取完成...")
                    import time
                    time.sleep(6)  # 等待 6 秒，确保异步网络请求完成

                    # 从 SharedPreferences 获取 PANPSC
                    app_pansc = self.rand_generator.get_pansc()
                    if app_pansc:
                        self.pansc = app_pansc
                        print(f"    [+] 从应用获取到 PANPSC: {self.pansc[:30]}...")
                    else:
                        print("    [-] 应用中暂无 PANPSC，将通过网络请求尝试")
            else:
                error = result.get('error') if result else 'Unknown'
                print(f"    [-] 登录失败: {error}")

        # 如果还是没有 PANPSC，通过网络请求获取
        if self.bduss and self.stoken and not self.pansc:
            print("[*] 尝试通过网络请求获取 PANPSC...")
            pansc = self._fetch_pansc_via_request()
            if pansc:
                self.pansc = pansc
                print(f"    [+] 获取到 PANPSC: {self.pansc[:30]}...")
            else:
                print("    [-] 未能获取到 PANPSC（某些接口可能不需要）")

        print("[+] 登录流程完成")
        return {
            'success': True,
            'pansc': self.pansc or '',
            'message': '登录流程完成',
            'uid': self.uid
        }

    def _fetch_pansc_via_request(self) -> Optional[str]:
        """通过发送网络请求获取 PANPSC"""
        try:
            bdstoken = self._get_bdstoken()
            # 尝试多个可能返回 PANPSC 的端点
            urls = [
                f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}",
                f"https://pan.baidu.com/api/quota?bdstoken={bdstoken}",
                f"https://pan.baidu.com/rest/2.0/membership/user?bdstoken={bdstoken}",
            ]

            headers = {
                'Cookie': f'BDUSS={self.bduss}; STOKEN={self.stoken}',
                'User-Agent': 'netdisk;9.6.8;22041216C;android-android;12;JSbridge4.0.0'
            }

            for url in urls:
                try:
                    response = requests.get(url, headers=headers, timeout=10)
                    print(f"    [*] 请求 {url.split('/')[-1]}: {response.status_code}")

                    # 尝试从响应中提取 PANPSC
                    pansc = self._extract_pansc_from_response(response)
                    if pansc:
                        return pansc

                    # 也从应用 SharedPreferences 检查（如果应用自动处理了）
                    if self.use_frida and self.rand_generator:
                        app_pansc = self.rand_generator.get_pansc()
                        if app_pansc:
                            return app_pansc
                except Exception as e:
                    print(f"    [-] 请求失败: {e}")
                    continue

        except Exception as e:
            print(f"    [-] 获取 PANPSC 失败: {e}")
        return None

    def _extract_pansc_from_response(self, response: requests.Response) -> Optional[str]:
        """从响应的 Set-Cookie 头中提取 PANPSC"""
        # 从 response.cookies 获取
        for cookie in response.cookies:
            if cookie.name == 'PANPSC':
                return cookie.value

        # 从 Set-Cookie 头获取
        set_cookie_headers = response.headers.get('Set-Cookie', '')
        if set_cookie_headers:
            match = re.search(r'PANPSC=([^;\s]+)', set_cookie_headers)
            if match:
                return match.group(1)

        return None

    def _get_uid_via_api(self) -> Optional[str]:
        """通过 API 获取 uid，同时尝试获取 PANPSC"""
        try:
            bdstoken = self._get_bdstoken()
            url = f"https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo&bdstoken={bdstoken}"
            headers = {
                'Cookie': f'BDUSS={self.bduss}; STOKEN={self.stoken}',
                'User-Agent': 'netdisk;9.6.8;PC'
            }
            response = requests.get(url, headers=headers, timeout=10)

            # 尝试提取 PANPSC
            pansc = self._extract_pansc_from_response(response)
            if pansc:
                self.pansc = pansc
                print(f"    [+] 获取到 PANPSC: {self.pansc[:30]}...")

            if response.text:
                data = json.loads(response.text)
                errno = data.get('errno', -1)
                if errno == 0:
                    uid = data.get('bduuid') or data.get('uk') or data.get('uid')
                    if uid:
                        return str(uid)
        except Exception as e:
            print(f"    [-] API 获取 uid 失败: {e}")
        return None

    def query_contacts(self, phones: Dict[str, str]) -> Dict:
        """
        查询通讯录匹配用户

        Args:
            phones: 手机号字典 {phone: name}

        Returns:
            API 响应结果
        """
        # 加密手机号
        user_list = self._encrypt_phones(phones)

        # 构建 URL 参数
        current_timestamp = str(int(time.time() * 1000))

        url_params = {
            'clienttype': '1',
            'channel': 'android_12_22041216C_bd-netdisk_1001190i',
            'version': '9.6.8',
            'vip': '0',  # 非会员账号
            'network_type': 'wifi',
            'time': current_timestamp,
            'logid': self._get_logid(),
            'apn_id': '1_-1',
            'freeisp': '0',
            'queryfree': '1',  # 正常请求使用 1
        }
        # 可选参数：只在有值时添加
        if self.devuid:
            url_params['devuid'] = self.devuid
        if self.cuid:
            url_params['cuid'] = self.cuid  # 不追加 devuid
        if self.firstlaunchtime:
            url_params['firstlaunchtime'] = self.firstlaunchtime

        base_url = f"https://pan.baidu.com/mbox/relation/query?{urllib.parse.urlencode(url_params)}"

        # 通过 Frida RPC 获取 rand
        rand = self._get_rand(base_url, current_timestamp)
        url_params['rand'] = rand

        url = f"https://pan.baidu.com/mbox/relation/query?{urllib.parse.urlencode(url_params)}"

        # POST 参数
        post_params = {
            'appid': '250528',
            'user_list': user_list,
            'encrypt': '1',
            'need_relation': '1',
            'bdstoken': self._get_bdstoken(),
        }

        # 添加 Cookie
        cookie_parts = [f"BDUSS={self.bduss}", f"STOKEN={self.stoken}"]
        if self.pansc:
            cookie_parts.append(f"PANPSC={self.pansc}")
        if self.bdpp_ndid:
            cookie_parts.append(f"BDPP_NDID={self.bdpp_ndid}")
        if self.bdpp_gid:
            cookie_parts.append(f"BDPP_GID={self.bdpp_gid}")
        self.headers['Cookie'] = "; ".join(cookie_parts)

        # 发送请求
        if self.debug:
            print(f"\n[DEBUG] ===== 请求详情 =====")
            print(f"[DEBUG] URL: {url}")
            print(f"[DEBUG] Method: POST")
            print(f"[DEBUG] Headers:")
            for k, v in self.headers.items():
                if k == 'Cookie':
                    print(f"  {k}: {v[:100]}..." if len(v) > 100 else f"  {k}: {v}")
                else:
                    print(f"  {k}: {v}")
            print(f"[DEBUG] POST Data:")
            for k, v in post_params.items():
                if k == 'user_list':
                    print(f"  {k}: {v[:100]}..." if len(v) > 100 else f"  {k}: {v}")
                else:
                    print(f"  {k}: {v}")
            print(f"[DEBUG] ======================\n")

        response = requests.post(url, data=post_params, headers=self.headers, timeout=30)

        if self.debug:
            print(f"\n[DEBUG] ===== 响应详情 =====")
            print(f"[DEBUG] Status Code: {response.status_code}")
            print(f"[DEBUG] Response Headers:")
            for k, v in response.headers.items():
                print(f"  {k}: {v}")
            print(f"[DEBUG] Response Body (first 500 chars):")
            print(f"  {response.text[:500]}")
            print(f"[DEBUG] ======================\n")

        # 解密响应
        return self._decrypt_response(response.text)

    def search_user(self, keyword: str, encrypt: int = 0, need_relation: int = 1,
                    vcode: str = None, vcode_input: str = None) -> Dict:
        """
        搜索用户（支持���户名、手机号、UK）

        Args:
            keyword: 搜索关键词（用户名/手机号/UK）
            encrypt: 是否加密 (1=加密, 0=不加密，默认0)
            need_relation: 是否需要关系信息 (1=需要, 0=不需要，默认1)
            vcode: 验证码 (可选)
            vcode_input: 验证码输入 (可选)

        Returns:
            API 响应结果
        """
        # 构建 user_list
        import zlib
        user_list_json = json.dumps([keyword], separators=(',', ':'))

        if encrypt == 1:
            # 加密模式：Base64(压缩(UTF-8编码的JSON))
            compressed = zlib.compress(user_list_json.encode('utf-8'))
            user_list = base64.b64encode(compressed).decode('utf-8')
        else:
            # 不加密模式：直接 JSON 数组
            user_list = user_list_json

        # 构建 URL 参数
        current_timestamp = str(int(time.time() * 1000))

        url_params = {
            'clienttype': '1',
            'channel': 'android_12_22041216C_bd-netdisk_1001190i',
            'version': '9.6.8',
            'vip': '0',  # 非会员账号
            'network_type': 'wifi',
            'time': current_timestamp,
            'logid': self._get_logid(),
        }
        # 可选参数：只在有值时添加
        if self.devuid:
            url_params['devuid'] = self.devuid
        if self.cuid:
            url_params['cuid'] = self.cuid  # 不追加 devuid
        if self.firstlaunchtime:
            url_params['firstlaunchtime'] = self.firstlaunchtime

        base_url = f"https://pan.baidu.com/api/user/search?{urllib.parse.urlencode(url_params)}"

        # 通过 Frida RPC 获取 rand
        rand = self._get_rand(base_url, current_timestamp)
        url_params['rand'] = rand

        url = f"https://pan.baidu.com/api/user/search?{urllib.parse.urlencode(url_params)}"

        # POST 参数
        post_params = {
            'appid': '250528',
            'user_list': user_list,
            'need_relation': str(need_relation),
            'encrypt': str(encrypt),
            'bdstoken': self._get_bdstoken(),
        }

        if vcode:
            post_params['vcode'] = vcode
        if vcode_input:
            post_params['input'] = vcode_input

        # 添加 Cookie
        cookie_parts = [f"BDUSS={self.bduss}", f"STOKEN={self.stoken}"]
        if self.pansc:
            cookie_parts.append(f"PANPSC={self.pansc}")
        if self.bdpp_ndid:
            cookie_parts.append(f"BDPP_NDID={self.bdpp_ndid}")
        if self.bdpp_gid:
            cookie_parts.append(f"BDPP_GID={self.bdpp_gid}")
        self.headers['Cookie'] = "; ".join(cookie_parts)

        # 发送请求
        response = requests.post(url, data=post_params, headers=self.headers, timeout=30)

        # 解析响应（这个接口通常不加密）
        try:
            return json.loads(response.text)
        except:
            # 如果返回的不是 JSON，可能需要解密
            return self._decrypt_response(response.text)
