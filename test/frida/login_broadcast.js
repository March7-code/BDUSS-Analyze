/**
 * 百度网盘 BDUSS 登录脚本 - 简化版
 * 登录后发送广播，让应用自己重新加载数据
 */

Java.perform(function() {
    console.log("[*] ========== 脚本已加载 ==========");

    var AccountUtils = null;
    var AuthBean = null;
    var loginMethod = null;

    // 延迟初始化
    setTimeout(function() {
        try {
            AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");

            console.log("[*] ========== 初始化完成 ==========");

            var instance = AccountUtils._();
            console.log("[+] 单例: " + instance);

            // 查找登录方法
            var methods = instance.getClass().getDeclaredMethods();
            for (var i = 0; i < methods.length; i++) {
                var m = methods[i];
                var params = m.getParameterTypes();
                if (params.length === 2 &&
                    params[0].getName().indexOf("AuthBean") !== -1 &&
                    params[1].getName() === "boolean") {
                    loginMethod = m;
                    console.log("[+] 找到登录方法: " + m.getName() + "(AuthBean, boolean)");
                    break;
                }
            }

        } catch (e) {
            console.log("[-] 初始化失败: " + e);
        }
    }, 2000);

    // ============================================
    // 登录函数
    // ============================================

    function loginWithBDUSS(bduss, stoken, ptoken, bduid, username) {
        return new Promise(function(resolve, reject) {
            setTimeout(function() {
                try {
                    console.log("\n[*] ========== 开始登录 ==========");

                    if (!AccountUtils || !AuthBean) {
                        throw new Error("类未初始化");
                    }

                    // 1. 获取单例
                    console.log("[1/3] 获取单例...");
                    var accountUtils = AccountUtils._();
                    console.log("[+] 单例: " + accountUtils);

                    // 2. 创建 AuthBean
                    console.log("\n[2/3] 创建 AuthBean 并设置字段...");
                    var authBean = AuthBean.$new();
                    authBean.bduss = bduss;
                    authBean.stoken = stoken;
                    authBean.bduid = bduid;
                    authBean.passportUname = username;
                    authBean.accountType = "0";
                    authBean.firstLogin = "0";
                    authBean.isBinded = 0;
                    authBean.osType = "0";

                    console.log("[+] AuthBean 已设置");

                    // 设置 ptoken
                    if (ptoken) {
                        try {
                            var fields = AccountUtils.class.getDeclaredFields();
                            for (var i = 0; i < fields.length; i++) {
                                var field = fields[i];
                                var modifiers = Java.use("java.lang.reflect.Modifier");
                                if (!modifiers.isStatic(field.getModifiers()) &&
                                    field.getType().getName() === "java.lang.String" &&
                                    field.getName().length <= 3 &&
                                    field.getName() !== "b" &&
                                    field.getName() !== "k" &&
                                    field.getName() !== "c" &&
                                    field.getName() !== "f") {
                                    field.setAccessible(true);
                                    field.set(accountUtils, ptoken);
                                    console.log("[+] ptoken 设置成功 (字段: " + field.getName() + ")");
                                    break;
                                }
                            }
                        } catch (e) {
                            console.log("[-] ptoken 设置失败: " + e);
                        }
                    }

                    // 3. 调用登录方法
                    console.log("\n[3/3] 调用登录方法...");

                    if (!loginMethod) {
                        var methods = accountUtils.getClass().getDeclaredMethods();
                        for (var i = 0; i < methods.length; i++) {
                            var m = methods[i];
                            var params = m.getParameterTypes();
                            if (params.length === 2 &&
                                params[0].getName().indexOf("AuthBean") !== -1 &&
                                params[1].getName() === "boolean") {
                                loginMethod = m;
                                break;
                            }
                        }
                    }

                    loginMethod.setAccessible(true);
                    var Boolean = Java.use("java.lang.Boolean");
                    var args = Java.array('java.lang.Object', [
                        authBean,
                        Boolean.valueOf(true)
                    ]);

                    loginMethod.invoke(accountUtils, args);
                    console.log("[+] 登录方法调用成功!");

                    // 4. 等待一下，然后发送广播通知
                    setTimeout(function() {
                        try {
                            console.log("\n[*] ========== 发送登录广播 ==========");
                            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");
                            var Intent = Java.use("android.content.Intent");
                            var Account = Java.use("com.baidu.netdisk.tradeplatform.Account");

                            var app = BaseApplication.getInstance();
                            var intent = Intent.$new("com.baidu.netdisk.ACTION_LOGIN");
                            app.sendBroadcast(intent, Account.PERMISSION_LOGOUT_BROADCAST_RECEIVER);
                            console.log("[+] 广播已发送");
                        } catch (e) {
                            console.log("[-] 发送广播失败: " + e);
                        }

                        console.log("\n[+] ========== 完成 ==========\n");
                        resolve({ success: true, message: "登录成功，请检查应用" });
                    }, 1000);

                } catch (e) {
                    console.log("\n[-] ========== 失败 ==========");
                    console.log("[-] 错误: " + e);
                    console.log("[-] 堆栈: " + e.stack);
                    resolve({ success: false, error: e.toString() });
                }
            }, 100);
        });
    }

    // ============================================
    // RPC 导出
    // ============================================

    rpc.exports = {
        login: function(bduss, stoken, ptoken, bduid, username) {
            return loginWithBDUSS(bduss, stoken, ptoken, bduid, username);
        }
    };

    console.log("[+] RPC 已导出\n");
});
