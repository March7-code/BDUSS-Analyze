/**
 * 百度网盘 BDUSS 登录脚本 - 动态方法查找版本
 *
 * 不依赖硬编码的方法名，运行时动态查找正确的登录方法
 */

Java.perform(function() {
    console.log("[*] ========== 脚本加载 ==========");

    try {
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
        var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

        console.log("[+] 类加载成功");

        // ============================================
        // 动态查找方法
        // ============================================

        function findMethods() {
            var methods = AccountUtils.class.getDeclaredMethods();
            var result = {
                singletonMethod: null,
                loginMethodWithBoolean: null,
                loginMethodWithoutBoolean: null,
                commitMethod: null
            };

            for (var i = 0; i < methods.length; i++) {
                var method = methods[i];
                var methodName = method.getName();
                var paramTypes = method.getParameterTypes();
                var returnType = method.getReturnType().getName();
                var modifiers = Java.use("java.lang.reflect.Modifier");

                // 查找单例方法: 静态方法，返回 AccountUtils
                if (modifiers.isStatic(method.getModifiers()) &&
                    returnType.indexOf("AccountUtils") !== -1 &&
                    paramTypes.length === 0) {
                    result.singletonMethod = methodName;
                }

                // 查找登录方法: 参数包含 AuthBean
                var hasAuthBean = false;
                for (var j = 0; j < paramTypes.length; j++) {
                    if (paramTypes[j].getName().indexOf("AuthBean") !== -1) {
                        hasAuthBean = true;
                        break;
                    }
                }

                if (hasAuthBean && returnType === "void") {
                    if (paramTypes.length === 1) {
                        result.loginMethodWithoutBoolean = methodName;
                    } else if (paramTypes.length === 2) {
                        result.loginMethodWithBoolean = methodName;
                    }
                }

                // 查找提交方法: 私有方法，无参数，返回 void
                if (modifiers.isPrivate(method.getModifiers()) &&
                    paramTypes.length === 0 &&
                    returnType === "void" &&
                    methodName.length <= 3) {
                    result.commitMethod = methodName;
                }
            }

            return result;
        }

        var foundMethods = findMethods();

        console.log("[*] 动态查找结果:");
        console.log("    单例方法: " + (foundMethods.singletonMethod || "未找到"));
        console.log("    登录方法(带boolean): " + (foundMethods.loginMethodWithBoolean || "未找到"));
        console.log("    登录方法(无boolean): " + (foundMethods.loginMethodWithoutBoolean || "未找到"));
        console.log("    提交方法: " + (foundMethods.commitMethod || "未找到"));

        if (!foundMethods.singletonMethod) {
            console.log("[-] 无法找到单例方法!");
            return;
        }

        // ============================================
        // Hook 登录方法观察调用
        // ============================================

        if (foundMethods.loginMethodWithBoolean) {
            try {
                var loginMethod = AccountUtils[foundMethods.loginMethodWithBoolean];
                loginMethod.overload('com.baidu.netdisk.account.model.AuthBean', 'boolean').implementation = function(authBean, z) {
                    console.log("[Hook] 登录方法被调用: " + foundMethods.loginMethodWithBoolean);
                    console.log("    bduss: " + ((authBean.bduss || "none")).substring(0, 20) + "...");
                    console.log("    bduid: " + (authBean.bduid || "none"));
                    console.log("    username: " + (authBean.passportUname || "none"));
                    console.log("    sendBroadcast: " + z);
                    return this[foundMethods.loginMethodWithBoolean](authBean, z);
                };
                console.log("[+] 已 Hook: " + foundMethods.loginMethodWithBoolean);
            } catch (e) {
                console.log("[-] Hook 失败: " + e);
            }
        }

        // ============================================
        // 登录函数
        // ============================================

        function loginWithBDUSS(bduss, stoken, ptoken, bduid, username) {
            try {
                console.log("\n[*] ========== 开始登录 ==========");

                // 1. 获取单例
                console.log("[1/5] 获取单例...");
                var accountUtils = AccountUtils[foundMethods.singletonMethod]();
                console.log("[+] 单例: " + accountUtils);

                // 2. 创建 AuthBean
                console.log("\n[2/5] 创建 AuthBean...");
                var authBean = AuthBean.$new();

                // 设置字段
                authBean.bduss = bduss;
                authBean.stoken = stoken;
                authBean.bduid = bduid;
                authBean.passportUname = username;
                authBean.accountType = "0";
                authBean.firstLogin = "0";
                authBean.isBinded = 0;
                authBean.osType = "0";

                console.log("[+] AuthBean 字段:");
                console.log("    bduss: " + bduss.substring(0, 20) + "...");
                console.log("    stoken: " + stoken.substring(0, 20) + "...");
                console.log("    bduid: " + bduid);
                console.log("    username: " + username);

                // 3. 设置 ptoken (通过反射查找字段)
                if (ptoken) {
                    console.log("\n[3/5] 设置 ptoken...");
                    try {
                        var fields = AccountUtils.class.getDeclaredFields();
                        var ptokenField = null;

                        for (var i = 0; i < fields.length; i++) {
                            var field = fields[i];
                            var modifiers = Java.use("java.lang.reflect.Modifier");
                            // 查找私有 String 字段
                            if (!modifiers.isStatic(field.getModifiers()) &&
                                field.getType().getName() === "java.lang.String" &&
                                field.getName().length <= 3) {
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
                } else {
                    console.log("\n[3/5] 跳过 ptoken");
                }

                // 4. 调用登录方法 - 使用反射调用，避免特殊方法名问题
                console.log("\n[4/5] 调用登录方法...");
                var loginMethodToCall = foundMethods.loginMethodWithBoolean || foundMethods.loginMethodWithoutBoolean;

                // 使用 Java 反射调用方法
                var AccountUtilsClass = accountUtils.getClass();
                var methods = AccountUtilsClass.getDeclaredMethods();
                var loginMethodObj = null;

                for (var i = 0; i < methods.length; i++) {
                    var m = methods[i];
                    if (m.getName() === loginMethodToCall) {
                        var paramTypes = m.getParameterTypes();
                        if (paramTypes.length === 2 &&
                            paramTypes[0].getName().indexOf("AuthBean") !== -1 &&
                            paramTypes[1].getName() === "boolean") {
                            loginMethodObj = m;
                            break;
                        }
                    }
                }

                if (loginMethodObj) {
                    loginMethodObj.setAccessible(true);
                    // 使用 Java 反射调用，将参数转换为 Java 对象数组
                    var Boolean = Java.use("java.lang.Boolean");
                    var args = Java.array('java.lang.Object', [
                        authBean,
                        Boolean.valueOf(true)
                    ]);
                    loginMethodObj.invoke(accountUtils, args);
                    console.log("[+] 登录方法调用完成 (通过反射)");
                } else {
                    throw new Error("无法找到登录方法对象");
                }

                // 5. 验证状态
                console.log("\n[5/5] 验证登录状态...");
                try {
                    // 查找返回 boolean 的方法 (检查登录状态)
                    var allMethods = AccountUtils.class.getDeclaredMethods();
                    var checkMethod = null;

                    for (var i = 0; i < allMethods.length; i++) {
                        var m = allMethods[i];
                        if (m.getReturnType().getName() === "boolean" &&
                            m.getParameterTypes().length === 0) {
                            var name = m.getName();
                            if (name === "_" || name === "__" || name === "___") {
                                try {
                                    var result = accountUtils[name]();
                                    console.log("[+] 登录状态: " + (result ? "已登录" : "未登录"));
                                } catch (e) {}
                                break;
                            }
                        }
                    }

                    // 获取 bduss 字段值
                    try {
                        var bdussValue = accountUtils.____();  // 通常这个方法返回 bduss
                        if (bdussValue) {
                            console.log("[+] 当前 BDUSS: " + bdussValue.substring(0, 20) + "...");
                        }
                    } catch (e) {}

                } catch (e) {
                    console.log("[-] 验证失败: " + e);
                }

                console.log("\n[+] ========== 完成 ==========\n");
                return { success: true, message: "登录成功" };

            } catch (e) {
                console.log("\n[-] ========== 失败 ==========");
                console.log("[-] 错误: " + e);
                console.log("[-] 堆栈: " + e.stack);
                return { success: false, error: e.toString() };
            }
        }

        // ============================================
        // RPC 导出
        // ============================================

        rpc.exports = {
            login: function(bduss, stoken, ptoken, bduid, username) {
                return loginWithBDUSS(bduss, stoken, ptoken, bduid, username);
            },
            getMethods: function() {
                return foundMethods;
            }
        };

        console.log("[+] RPC 已导出\n");

    } catch (e) {
        console.log("[-] 脚本初始化失败: " + e.stack);
    }
});
