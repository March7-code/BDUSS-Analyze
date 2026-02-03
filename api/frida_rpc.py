# -*- coding: utf-8 -*-
"""
Frida RPC 模块 - 用于与百度网盘应用交互

将原本“登录 + PANPSC 获取”合并在一个超长脚本的逻辑拆分为两个模块脚本：
- api/frida_scripts/login.js: 只负责设置登录状态
- api/frida_scripts/pansc.js: 只负责触发/读取 PANPSC
"""

import json
import os
import time
import threading
from typing import Dict, Optional, Iterable

try:
    import frida

    FRIDA_AVAILABLE = True
except ImportError:
    FRIDA_AVAILABLE = False


# Frida RPC 脚本（常驻：用于 rand / 读取信息等轻量 RPC）
RPC_SCRIPT = """
/* VERSION: 2025-01-05-v4 - 多种方式触发PANPSC获取 */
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
        doLogin: function(bduss, stoken, uid, username) {
            try {
                var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
                var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
                var AccountService = Java.use("com.baidu.netdisk.account.service.__");

                var context = ActivityThread.currentApplication();
                var sapiContext = SapiContext.getInstance(context);

                // 创建 SapiAccount 对象
                var account = SapiAccount.$new();
                account.bduss = bduss;
                account.stoken = stoken;
                account.ptoken = stoken;  // 关键！webLogin 需要 ptoken
                account.uid = uid;
                account.username = username || "";
                account.displayname = username || "";

                // 保存到 SapiContext
                sapiContext.setCurrentAccount(account);

                // 使用 Java 反射设置 AccountUtils 的私有字段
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
                usernameField.set(utils, username || "");

                // 验证登录状态
                var isLogin = utils.isLogin();

                // 如果登录成功，尝试多种方式触发 PANPSC 获取
                if (isLogin) {
                    // 方式1: 直接调用 AccountService.m742_()
                    try {
                        AccountService.m742_(context, null);
                    } catch(e) {
                        // ignore
                    }

                    // 方式2: 触发权益查询
                    try {
                        AccountService.____(context, null);
                    } catch(e) {
                        // ignore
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
        triggerPanscFetch: function() {
            try {
                var AccountService = Java.use("com.baidu.netdisk.account.service.__");
                var ActivityThread = Java.use("android.app.ActivityThread");
                var context = ActivityThread.currentApplication();

                // 尝试多种方式触发PANPSC获取
                var methods = [];

                // 方式1: VIP状态查询
                try {
                    AccountService.m742_(context, null);
                    methods.push("m742_ (VIP query)");
                } catch(e) {
                    methods.push("m742_ failed: " + e.toString());
                }

                // 方式2: 权益查询
                try {
                    AccountService.____(context, null);
                    methods.push("____ (privilege query)");
                } catch(e) {
                    methods.push("____ failed: " + e.toString());
                }

                // 方式3: 过期消息
                try {
                    AccountService.m743_(context, null, 0);
                    methods.push("m743_ (overdue msg)");
                } catch(e) {
                    methods.push("m743_ failed: " + e.toString());
                }

                return { success: true, methods: methods };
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


class BaiduRandGenerator:
    """Frida RPC Rand 生成器"""

    def __init__(self):
        self.device = None
        self.session = None
        self.script = None
        self.connected = False
        self._scripts_dir = os.path.join(os.path.dirname(__file__), "frida_scripts")

    def _read_script_file(self, filename: str) -> str:
        path = os.path.join(self._scripts_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def _render_template(self, template: str, replacements: Dict[str, str]) -> str:
        rendered = template
        for key, value in replacements.items():
            rendered = rendered.replace(key, value)
        return rendered

    def _run_ephemeral_script(
        self,
        script_source: str,
        done_types: Iterable[str],
        timeout_s: int,
        label: str,
    ) -> Dict:
        if not self.connected:
            if not self.connect():
                return {"ok": False, "error": "not connected", "pansc": "", "messages": []}

        done = threading.Event()
        result = {"ok": True, "pansc": "", "messages": [], "error": ""}
        done_type_set = set(done_types)
        script_obj = None

        def on_message(message, data):
            if message.get("type") == "send":
                payload = message.get("payload")
                result["messages"].append(payload)

                if isinstance(payload, dict):
                    payload_type = payload.get("type", "info")
                    msg_text = payload.get("message", "")

                    if payload_type == "success":
                        pansc_val = payload.get("pansc", "") or ""
                        if pansc_val:
                            result["pansc"] = pansc_val
                            print(f"    [+] [{label}] {msg_text}: {pansc_val[:50]}...")
                        else:
                            print(f"    [+] [{label}] {msg_text}")
                        if "success" in done_type_set:
                            done.set()
                        return

                    if payload_type == "error":
                        result["ok"] = False
                        result["error"] = msg_text
                        print(f"    [-] [{label}] 错误: {msg_text}")
                        done.set()
                        return

                    # debug 类型的消息更详细的输出
                    if payload_type == "debug":
                        step = payload.get("step", "")
                        print(f"    [D] [{label}] Step {step}: {msg_text}")
                        # 打印所有字段（除了 type, message, step）
                        for k, v in payload.items():
                            if k not in ("type", "message", "step"):
                                print(f"        {k}: {v}")
                        return

                    detail_parts = []
                    for k, v in payload.items():
                        if k not in ("type", "message"):
                            detail_parts.append(f"{k}={v}")
                    details = ", ".join(detail_parts) if detail_parts else ""
                    if msg_text:
                        print(f"    [*] [{label}] {msg_text}")
                    if details:
                        print(f"        [{label}] {details}")

                    if payload_type in done_type_set:
                        done.set()
                else:
                    print(f"    [*] [{label}] {payload}")
            elif message.get("type") == "error":
                result["ok"] = False
                result["error"] = str(message)
                print(f"    [-] [{label}] Frida 错误: {message}")
                done.set()

        try:
            script_obj = self.session.create_script(script_source)
            script_obj.on("message", on_message)
            script_obj.load()
            done.wait(timeout=timeout_s)
            if not done.is_set():
                result["ok"] = False
                result["error"] = f"timeout after {timeout_s}s"
                print(f"    [-] [{label}] 超时: {timeout_s}s")
            return result
        except Exception as e:
            return {"ok": False, "error": str(e), "pansc": "", "messages": []}
        finally:
            try:
                if script_obj is not None:
                    script_obj.unload()
            except Exception:
                pass

    def connect(self):
        """连接到 Frida 和百度网盘进程"""
        if not FRIDA_AVAILABLE:
            return False

        try:
            self.device = frida.get_usb_device(timeout=5)

            target_pid = None
            for proc in self.device.enumerate_processes():
                if proc.name == "百度网盘" or proc.name == "com.baidu.netdisk":
                    target_pid = proc.pid
                    break

            if not target_pid:
                print("[-] 未找到百度网盘进程")
                return False

            self.session = self.device.attach(target_pid)
            self.script = self.session.create_script(RPC_SCRIPT)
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
            if result["success"]:
                return result["rand"]
        except Exception as e:
            print(f"[-] RPC 调用失败: {e}")
        return None

    def get_account_info(self):
        """从应用获取账户信息"""
        if not self.connected:
            if not self.connect():
                return None

        try:
            result = self.script.exports_sync.get_account_info()
            if result["success"]:
                return {
                    "bduss": result.get("bduss", ""),
                    "stoken": result.get("stoken", ""),
                    "uid": result.get("uid", ""),
                    "isLogin": result.get("isLogin", False),
                }
        except Exception as e:
            print(f"[-] RPC get_account_info 调用失败: {e}")
        return None

    def do_login(self, bduss: str, stoken: str, uid: str, user_name: str = "") -> Optional[Dict]:
        """
        旧式 RPC 登录（保留兼容）：RPC_SCRIPT.exports.doLogin
        """
        if not self.connected:
            if not self.connect():
                return None

        try:
            result = self.script.exports_sync.do_login(bduss, stoken, uid, user_name)
            if result is None:
                print("    [-] RPC 返回 None")
                return None
            if result.get("success"):
                return {
                    "success": result.get("success", False),
                    "isLogin": result.get("isLogin", False),
                    "bduss": result.get("bduss", ""),
                    "uid": result.get("uid", ""),
                    "username": result.get("username", ""),
                    "error": result.get("error", ""),
                }
            return result
        except Exception as e:
            print(f"    [-] RPC do_login 调用失败: {e}")
            import traceback

            traceback.print_exc()
        return None

    def get_pansc(self) -> Optional[str]:
        """从应用 SharedPreferences 获取 PANPSC"""
        if not self.connected:
            if not self.connect():
                return None

        try:
            result = self.script.exports_sync.get_pansc_value()
            if result["success"]:
                return result.get("pansc", "")
        except Exception as e:
            print(f"[-] RPC get_pansc_value 调用失败: {e}")
        return None

    def refresh_pansc(self, wait_time: int = 6) -> Optional[str]:
        """
        触发 PANPSC 刷新并等待获取（优先使用 pansc.js 模块）
        """
        if not self.connected:
            if not self.connect():
                return None

    def run_login_module(
        self,
        bduss: str,
        stoken: str,
        uid: str,
        user_name: str,
        ptoken: Optional[str] = None,
        login_method: int = 0,
        wait_time: int = 10,
        display_name: Optional[str] = None,
        cuid: Optional[str] = None,
    ) -> Dict:
        """仅运行登录脚本模块（api/frida_scripts/login.js），用于定位登录流程问题。"""
        if not self.connected and not self.connect():
            return {"ok": False, "error": "not connected"}

        if ptoken is None:
            ptoken = stoken

        if not user_name:
            return {"ok": False, "error": "missing user_name"}

        if display_name is None:
            display_name = user_name

        def escape_js_value(s: str) -> str:
            return (s or "").replace("\\", "\\\\").replace('"', '\\"')

        tpl = self._read_script_file("login.js")
        src = self._render_template(
            tpl,
            {
                "__BDUSS__": escape_js_value(bduss),
                "__STOKEN__": escape_js_value(stoken),
                "__PTOKEN__": escape_js_value(ptoken),
                "__UID__": escape_js_value(uid),
                "__USERNAME__": escape_js_value(user_name),
                "__DISPLAYNAME__": escape_js_value(display_name),
                "__LOGIN_METHOD__": str(int(login_method)),
                "__CUID__": escape_js_value(cuid or ""),
            },
        )
        return self._run_ephemeral_script(
            src, done_types=("login_done",), timeout_s=max(8, int(wait_time) + 5), label="login"
        )

    def run_pansc_module(self, method: str = "all", wait_time: int = 10, clear_first: bool = False) -> Dict:
        """仅运行 PANPSC 脚本模块（api/frida_scripts/pansc.js），用于定位 PANPSC 触发/读取问题。"""
        if not self.connected and not self.connect():
            return {"ok": False, "error": "not connected", "pansc": ""}

        use_method_1 = method in ("1", "action_vip", "all")
        use_method_2 = method in ("2", "privilege", "all")
        use_method_3 = method in ("3", "4", "overdue", "all")  # 兼容旧参数 4

        tpl = self._read_script_file("pansc.js")
        src = self._render_template(
            tpl,
            {
                "__USE_METHOD_1__": "1" if use_method_1 else "0",
                "__USE_METHOD_2__": "1" if use_method_2 else "0",
                "__USE_METHOD_3__": "1" if use_method_3 else "0",
                "__CLEAR_FIRST__": "1" if clear_first else "0",
                "__WAIT_MS__": str(max(1000, int(wait_time) * 1000)),
            },
        )
        return self._run_ephemeral_script(
            src, done_types=("success", "pansc_done"), timeout_s=max(8, int(wait_time) + 5), label="pansc"
        )

        try:
            pansc_tpl = self._read_script_file("pansc.js")
            pansc_src = self._render_template(
                pansc_tpl,
                {
                    "__USE_METHOD_1__": "1",
                    "__USE_METHOD_2__": "1",
                    "__USE_METHOD_3__": "1",
                    "__WAIT_MS__": str(max(1000, int(wait_time) * 1000)),
                },
            )
            print("[*] 执行 PANPSC 获取脚本模块(刷新)...")
            res = self._run_ephemeral_script(
                pansc_src,
                done_types=("success", "pansc_done"),
                timeout_s=max(8, int(wait_time) + 5),
                label="pansc",
            )
            if res.get("pansc"):
                return res["pansc"]
            return self.get_pansc()
        except Exception:
            # 兜底：旧逻辑
            try:
                result = self.script.exports_sync.triggerPanscFetch()
                if not result.get("success"):
                    print(f"[-] 触发 PANPSC 刷新失败: {result.get('error')}")
                    return None
                print(f"[*] 已触发 {len(result.get('methods', []))} 种刷新方式")
                print(f"[*] 等待 {wait_time} 秒让异步请求完成...")
                time.sleep(wait_time)
                return self.get_pansc()
            except Exception as e:
                print(f"[-] RPC refresh_pansc 调用失败: {e}")
                return None

    def do_full_login_and_get_pansc(
        self,
        bduss: str,
        stoken: str,
        uid: str,
        wait_time: int = 10,
        method: str = "1",
        ptoken: str = None,
        login_method: int = 0,
        user_name: str = "",
    ) -> Optional[str]:
        """
        完整登录流程并获取 PANPSC

        执行顺序：
        1) 运行 login.js：只做登录态设置
        2) 运行 pansc.js：只触发/读取 PANPSC
        """
        if not self.connected:
            if not self.connect():
                return None

        if not user_name:
            print("[-] 缺少 user_name：必须使用 aiotieba self_info 的 user_name 设置登录态")
            return None

        # method 映射（保持当前实现）：1=ACTION_IS_VIP, 2=PRIVILEGE_CHANGED, 3=GET_VIP_OVERDUE_MSG, all=全部
        use_method_1 = method in ("1", "action_vip", "all")
        use_method_2 = method in ("2", "privilege", "all")
        use_method_3 = method in ("3", "4", "overdue", "all")  # 兼容旧参数 4

        print(f"[*] PANPSC获取方法: method='{method}'")
        print(f"    方式1(ACTION_IS_VIP): {use_method_1}")
        print(f"    方式2(PRIVILEGE_CHANGED): {use_method_2}")
        print(f"    方式3(GET_VIP_OVERDUE_MSG): {use_method_3}")

        if ptoken is None:
            ptoken = stoken

        def escape_js_value(s: str) -> str:
            return (s or "").replace("\\", "\\\\").replace('"', '\\"')

        # 1) 登录模块
        try:
            print("[*] 执行登录脚本模块...")
            login_res = self.run_login_module(
                bduss=bduss,
                stoken=stoken,
                uid=uid,
                ptoken=ptoken,
                login_method=login_method,
                wait_time=wait_time,
                user_name=user_name,
            )
            if not login_res.get("ok"):
                print(f"[-] 登录脚本模块失败: {login_res.get('error')}")
        except Exception as e:
            print(f"[-] 加载/执行登录脚本模块失败: {e}")

        # 2) PANPSC 模块
        try:
            print("[*] 执行 PANPSC 获取脚本模块...")
            pansc_res = self.run_pansc_module(method=method, wait_time=wait_time)
            if pansc_res.get("pansc"):
                return pansc_res["pansc"]
        except Exception as e:
            print(f"[-] 加载/执行 PANPSC 脚本模块失败: {e}")

        return self.get_pansc()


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

        target_pid = None
        for proc in device.enumerate_processes():
            if proc.name == "百度网盘" or proc.name == "com.baidu.netdisk":
                target_pid = proc.pid
                break

        if not target_pid:
            print("[-] 未找到百度网盘进程，请确保应用正在运行")
            return None

        session = device.attach(target_pid)

        script = """
        Java.perform(function() {
            try {
                var ______ = Java.use('com.baidu.netdisk.kernel.architecture.config.____');
                var prefs = ______.yB();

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

        result: Dict = {}

        def on_message(message, data):
            nonlocal result
            if message["type"] == "send":
                result = message["payload"]
            elif message["type"] == "error":
                print(f"[-] Frida 错误: {message}")

        rpc_script = session.create_script(script)
        rpc_script.on("message", on_message)
        rpc_script.load()

        time.sleep(2)
        session.detach()

        if result.get("hasData") and result.get("bduss"):
            return {"bduss": result["bduss"], "stoken": result.get("stoken") or "", "uid": result.get("uid") or ""}

        print("[-] 应用中没有找到登录凭据，请先在应用中登录")
        return None

    except Exception as e:
        print(f"[-] 从应用提取凭据失败: {e}")
        return None


def fetch_pansc_via_frida(
    bduss: str,
    stoken: str,
    uid: str,
    user_name: str,
    wait_time: int = 10,
    method: str = "1",
    ptoken: str = None,
    login_method: int = 0,
) -> Optional[str]:
    """通过 Frida 完整登录流程获取 PANPSC（便捷函数）"""
    if not FRIDA_AVAILABLE:
        print("[-] Frida 不可用，无法获取 PANPSC")
        return None

    generator = BaiduRandGenerator()
    return generator.do_full_login_and_get_pansc(bduss, stoken, uid, wait_time, method, ptoken, login_method, user_name)


def login_and_get_pansc(
    bduss: str,
    stoken: str,
    ptoken: Optional[str] = None,
    wait_time: int = 10,
    method: str = "1",
    login_method: int = 0,
) -> Optional[str]:
    """
    完整登录流程获取 PANPSC（自动获取 UID）

    Args:
        bduss: 百度 BDUSS
        stoken: 百度 STOKEN
        ptoken: 百度 PTOKEN（可选，优先使用此值）
        wait_time: 等待时间（秒）
        method: PANPSC 获取方式
        login_method: 登录方式 (0-4)
    """
    if not FRIDA_AVAILABLE:
        print("[-] Frida 不可用，无法获取 PANPSC")
        return None

    # 如果未传入 PTOKEN，尝试从配置文件读取
    if ptoken is None:
        try:
            from baidu_config import PTOKEN
            ptoken = PTOKEN
        except ImportError:
            pass

    if ptoken:
        print(f"[+] 使用 PTOKEN: {ptoken[:20]}...")

    # 获取 uid + user_name：必须使用 aiotieba 的 self_info（与 app/rand/login 保持一致）
    print("[*] 正在通过 aiotieba 获取 uid/user_name...")
    try:
        import asyncio
        import aiotieba as tb

        async def get_self():
            async with tb.Client(bduss) as client:
                info = await client.get_self_info(tb.ReqUInfo.ALL)
                uid_val = str(getattr(info, "user_id", "") or "")
                user_name = str(getattr(info, "user_name", "") or "")
                return uid_val, user_name

        try:
            uid_val, user_name = asyncio.run(get_self())
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                uid_val, user_name = loop.run_until_complete(get_self())
            finally:
                loop.close()

        if not uid_val or not user_name:
            print("[-] aiotieba 未返回 uid/user_name")
            return None

        print(f"[+] UID: {uid_val}")
        print(f"[+] user_name: {user_name}")
        return fetch_pansc_via_frida(bduss, stoken, uid_val, user_name, wait_time, method, ptoken, login_method)
    except Exception as e:
        print(f"[-] aiotieba 获取 uid 失败: {e}")
        return None
