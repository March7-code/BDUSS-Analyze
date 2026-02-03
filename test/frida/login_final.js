/**
 * 百度网盘 BDUSS 登录脚本 - 最终版本
 * 使用 Java 反射调用登录方法，解决混淆问题
 */

Java.perform(function() {
    console.log("[*] ========== 脚本已加载 ==========");

    var AccountUtils = null;
    var AuthBean = null;
    var loginMethod = null;

    // 延迟初始化，等待应用完全启动
    setTimeout(function() {
        try {
            AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");

            console.log("[*] ========== 初始化完成 ==========");

            // 获取单例
            var instance = AccountUtils._();
            console.log("[+] 单例: " + instance);

            // 查找登录方法 (反射方式)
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

            if (!loginMethod) {
                console.log("[-] 未找到登录方法");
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
            // 使用 setTimeout 确保初始化完成
            setTimeout(function() {
                try {
                    console.log("\n[*] ========== 开始登录 ==========");

                    if (!AccountUtils || !AuthBean) {
                        throw new Error("类未初始化，请稍后再试");
                    }

                    // 1. 获取单例
                    console.log("[1/4] 获取单例...");
                    var accountUtils = AccountUtils._();
                    console.log("[+] 单例: " + accountUtils);

                    // 2. 创建 AuthBean 并设置字段
                    console.log("\n[2/4] 创建 AuthBean...");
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
                    console.log("    bduss: " + bduss.substring(0, 20) + "...");
                    console.log("    bduid: " + bduid);
                    console.log("    username: " + username);

                    // 3. 设置 ptoken 字段
                    console.log("\n[3/4] 设置 ptoken...");
                    if (ptoken) {
                        try {
                            var fields = AccountUtils.class.getDeclaredFields();
                            var ptokenField = null;

                            for (var i = 0; i < fields.length; i++) {
                                var field = fields[i];
                                var modifiers = Java.use("java.lang.reflect.Modifier");
                                if (!modifiers.isStatic(field.getModifiers()) &&
                                    field.getType().getName() === "java.lang.String" &&
                                    field.getName().length <= 3 &&
                                    field.getName() !== "b" &&
                                    field.getName() !== "k" &&
                                    field.getName() !== "c") {
                                    ptokenField = field;
                                    break;
                                }
                            }

                            if (ptokenField) {
                                ptokenField.setAccessible(true);
                                ptokenField.set(accountUtils, ptoken);
                                console.log("[+] ptoken 设置成功 (字段: " + ptokenField.getName() + ")");
                            }
                        } catch (e) {
                            console.log("[-] ptoken 设置失败: " + e);
                        }
                    }

                    // 4. 使用反射调用登录方法
                    console.log("\n[4/4] 调用登录方法...");

                    if (!loginMethod) {
                        // 如果之前没找到，重新查找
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

                    if (!loginMethod) {
                        throw new Error("无法找到登录方法");
                    }

                    loginMethod.setAccessible(true);
                    var Boolean = Java.use("java.lang.Boolean");
                    var args = Java.array('java.lang.Object', [
                        authBean,
                        Boolean.valueOf(true)
                    ]);

                    loginMethod.invoke(accountUtils, args);
                    console.log("[+] 登录方法调用成功!");

                    console.log("\n[+] ========== 完成 ==========\n");
                    resolve({ success: true, message: "登录成功" });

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

    console.log("[+] RPC 已导出，等待初始化...\n");
});
