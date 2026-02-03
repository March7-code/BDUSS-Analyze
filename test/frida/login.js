/**
 * 百度网盘 BDUSS 登录 Frida 脚本
 *
 * 登录逻辑分析 (基于 JADX 反编译):
 *
 * 1. AccountUtils.m1326_() -> 获取单例实例
 * 2. 创建 AuthBean 并设置字段 (bduss, stoken, bduid, passportUname 等)
 * 3. AccountUtils.m1335_(authBean, true) -> 执行登录
 *
 * 登录方法 m1335_ 内部流程:
 *   - __(authBean) -> 将 AuthBean 数据复制到内部字段
 *   - E() -> 将账户信息提交到数据库 (私有方法)
 *   - 发送 ACTION_LOGIN 广播
 *
 * 使用方式：
 *   frida -U -f com.baidu.netdisk -l login.js
 * 或在 Python 中: script.exports.login(bduss, stoken, ptoken, bduid, username)
 */

Java.perform(function() {
    console.log("[*] Frida 脚本已加载");

    try {
        // 获取类引用
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
        var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

        console.log("[+] 类加载成功");

        // ============================================
        // 配置区 - 根据实际情况修改混淆后的方法名
        // ============================================

        var CONFIG = {
            // 单例获取方法 (默认: m1326_)
            singletonMethod: "m1326_",

            // 登录方法 (默认: m1335_)
            loginMethod: "m1335_",

            // 数据提交方法 (私有方法，默认: E)
            commitMethod: "E",

            // ptoken 字段名 (AccountUtils 私有字段，默认: d)
            ptokenField: "d"
        };

        console.log("[*] 配置:");
        console.log("    单例方法: " + CONFIG.singletonMethod);
        console.log("    登录方法: " + CONFIG.loginMethod);
        console.log("    提交方法: " + CONFIG.commitMethod);
        console.log("    ptoken字段: " + CONFIG.ptokenField);

        // ============================================
        // Hook 登录方法以便观察调用
        // ============================================

        try {
            var loginMethod = AccountUtils[CONFIG.loginMethod];
            if (loginMethod) {
                loginMethod.overload('com.baidu.netdisk.account.model.AuthBean', 'boolean').implementation = function(authBean, z) {
                    console.log("[Hook] 登录方法被调用!");
                    console.log("    bduss: " + (authBean.bduss || "null").substring(0, 20) + "...");
                    console.log("    bduid: " + (authBean.bduid || "null"));
                    console.log("    username: " + (authBean.passportUname || "null"));
                    console.log("    发送广播: " + z);
                    return this[CONFIG.loginMethod](authBean, z);
                };
                console.log("[+] 已 Hook 登录方法");
            }
        } catch (e) {
            console.log("[-] Hook 登录方法失败: " + e);
        }

        // ============================================
        // 登录函数
        // ============================================

        function loginWithBDUSS(bduss, stoken, ptoken, bduid, username) {
            try {
                console.log("\n[*] ========== 开始登录流程 ==========");

                // 1. 获取单例实例
                console.log("[1/6] 获取 AccountUtils 单例...");
                var accountUtils = AccountUtils[CONFIG.singletonMethod]();
                console.log("[+] 单例获取成功: " + accountUtils);

                // 2. 创建 AuthBean
                console.log("\n[2/6] 创建 AuthBean...");
                var authBean = AuthBean.$new();
                console.log("[+] AuthBean 创建成功");

                // 3. 设置 AuthBean 字段
                console.log("\n[3/6] 设置 AuthBean 字段...");
                authBean.bduss = bduss;
                authBean.stoken = stoken;
                authBean.bduid = bduid;
                authBean.passportUname = username;

                // 可选字段
                authBean.accountType = "0";
                authBean.firstLogin = "0";
                authBean.isBinded = 0;
                authBean.osType = "0";

                console.log("[+] AuthBean 字段设置完成:");
                console.log("    bduss: " + bduss.substring(0, 20) + "...");
                console.log("    stoken: " + stoken.substring(0, 20) + "...");
                console.log("    bduid: " + bduid);
                console.log("    username: " + username);

                // 4. 设置 ptoken (通过反射)
                if (ptoken) {
                    console.log("\n[4/6] 设置 ptoken...");
                    try {
                        var AccountUtilsClass = accountUtils.getClass();
                        var ptokenField = AccountUtilsClass.getDeclaredField(CONFIG.ptokenField);
                        ptokenField.setAccessible(true);
                        ptokenField.set(accountUtils, ptoken);
                        console.log("[+] ptoken 设置成功: " + ptoken.substring(0, 20) + "...");
                    } catch (e) {
                        console.log("[-] ptoken 设置失败: " + e);
                    }
                }

                // 5. 调用登录方法
                console.log("\n[5/6] 调用登录方法 " + CONFIG.loginMethod + "...");
                accountUtils[CONFIG.loginMethod](authBean, true);
                console.log("[+] 登录方法调用成功!");

                // 6. 验证登录状态
                console.log("\n[6/6] 验证登录状态...");
                try {
                    // 检查是否登录
                    var isLoggedIn = accountUtils.___();  // ___() 方法返回登录状态
                    console.log("[+] 登录状态: " + (isLoggedIn ? "已登录" : "未登录"));

                    // 获取用户信息
                    var bdussValue = accountUtils.____();  // ____() 返回 bduss
                    var bduidValue = accountUtils.______();  // ______() 返回 bduid
                    var usernameValue = accountUtils.a();  // a() 返回用户名

                    console.log("[+] 当前账户信息:");
                    console.log("    BDUSS: " + (bdussValue || "null").substring(0, 20) + "...");
                    console.log("    BDUID: " + (bduidValue || "null"));
                    console.log("    用户名: " + (usernameValue || "null"));
                } catch (e) {
                    console.log("[-] 验证登录状态失败: " + e);
                }

                console.log("\n[+] ========== 登录流程完成 ==========\n");
                return { success: true, message: "登录成功" };

            } catch (e) {
                console.log("\n[-] ========== 登录失败 ==========");
                console.log("[-] 错误: " + e);
                console.log("[-] 堆栈: " + e.stack);
                return { success: false, error: e.toString() };
            }
        }

        // ============================================
        // 辅助函数：检查登录状态
        // ============================================

        function checkLoginStatus() {
            try {
                console.log("\n[*] ========== 检查登录状态 ==========");

                var accountUtils = AccountUtils[CONFIG.singletonMethod]();

                var isLoggedIn = accountUtils.___();
                console.log("[+] 登录状态: " + (isLoggedIn ? "已登录" : "未登录"));

                if (isLoggedIn) {
                    console.log("[+] 账户信息:");
                    console.log("    BDUSS: " + (accountUtils.____() || "").substring(0, 20) + "...");
                    console.log("    BDUID: " + (accountUtils.______() || ""));
                    console.log("    用户名: " + (accountUtils.a() || ""));
                    console.log("    昵称: " + (accountUtils.k() || ""));
                    console.log("    头像: " + (accountUtils.l() || ""));

                    var uk = accountUtils.g();
                    if (uk > 0) {
                        console.log("    UK: " + uk);
                    }
                }

                return {
                    success: true,
                    isLoggedIn: isLoggedIn,
                    bduss: accountUtils.____(),
                    bduid: accountUtils.______(),
                    username: accountUtils.a(),
                    nickname: accountUtils.k()
                };
            } catch (e) {
                console.log("[-] 错误: " + e);
                return { success: false, error: e.toString() };
            }
        }

        // ============================================
        // 辅助函数：登出
        // ============================================

        function logout() {
            try {
                console.log("\n[*] ========== 执行登出 ==========");

                var accountUtils = AccountUtils[CONFIG.singletonMethod]();

                // 调用登出方法 m1333_
                accountUtils.m1333_(BaseApplication.getInstance());

                console.log("[+] 登出成功");
                return { success: true };
            } catch (e) {
                console.log("[-] 登出失败: " + e);
                return { success: false, error: e.toString() };
            }
        }

        // ============================================
        // 导出 RPC 接口
        // ============================================

        rpc.exports = {
            // 登录
            login: function(bduss, stoken, ptoken, bduid, username) {
                return loginWithBDUSS(bduss, stoken, ptoken, bduid, username);
            },

            // 检查登录状态
            checkStatus: function() {
                return checkLoginStatus();
            },

            // 登出
            logout: function() {
                return logout();
            },

            // 更新配置
            setConfig: function(key, value) {
                CONFIG[key] = value;
                console.log("[+] 配置已更新: " + key + " = " + value);
                return { success: true };
            },

            // 获取配置
            getConfig: function() {
                return CONFIG;
            }
        };

        console.log("[+] RPC 接口已导出");
        console.log("[+] 脚本初始化完成\n");

    } catch (e) {
        console.log("[-] 脚本初始化失败: " + e.stack);
    }
});
