/**
 * 百度网盘 BDUSS 登录脚本 - 简化版本
 * 动态查找方法并调用登录
 */

Java.perform(function() {
    console.log("[*] ========== 脚本加载 ==========");

    try {
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
        var Boolean = Java.use("java.lang.Boolean");

        console.log("[+] 类加载成功");

        // ============================================
        // 动态查找方法
        // ============================================

        function findMethods() {
            var methods = AccountUtils.class.getDeclaredMethods();
            var result = {
                singletonMethod: null,
                loginMethodWithBoolean: null,
                loginMethodWithoutBoolean: null
            };

            for (var i = 0; i < methods.length; i++) {
                var method = methods[i];
                var methodName = method.getName();
                var paramTypes = method.getParameterTypes();
                var returnType = method.getReturnType().getName();
                var modifiers = Java.use("java.lang.reflect.Modifier");

                // 单例方法: 静态方法，返回 AccountUtils，无参数
                if (modifiers.isStatic(method.getModifiers()) &&
                    returnType.indexOf("AccountUtils") !== -1 &&
                    paramTypes.length === 0) {
                    result.singletonMethod = methodName;
                }

                // 登录方法: 参数包含 AuthBean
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
            }

            return result;
        }

        var foundMethods = findMethods();

        console.log("[*] 动态查找结果:");
        console.log("    单例方法: " + foundMethods.singletonMethod);
        console.log("    登录方法(2参数): " + foundMethods.loginMethodWithBoolean);
        console.log("    登录方法(1参数): " + foundMethods.loginMethodWithoutBoolean);

        if (!foundMethods.singletonMethod || !foundMethods.loginMethodWithBoolean) {
            console.log("[-] 无法找到必要的方法!");
            return;
        }

        // ============================================
        // 登录函数
        // ============================================

        function loginWithBDUSS(bduss, stoken, ptoken, bduid, username) {
            try {
                console.log("\n[*] ========== 开始登录 ==========");

                // 1. 获取单例
                console.log("[1/4] 获取单例...");
                var accountUtils = AccountUtils[foundMethods.singletonMethod]();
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
                            // 查找私有 String 字段，字段名长度 <= 3
                            if (!modifiers.isStatic(field.getModifiers()) &&
                                field.getType().getName() === "java.lang.String" &&
                                field.getName().length <= 3 &&
                                field.getName() !== "b" &&  // 用户名字段
                                field.getName() !== "k" &&  // bduss字段
                                field.getName() !== "c") {  // bduid字段
                                ptokenField = field;
                                break;
                            }
                        }

                        if (ptokenField) {
                            ptokenField.setAccessible(true);
                            ptokenField.set(accountUtils, ptoken);
                            console.log("[+] ptoken 设置成功 (字段: " + ptokenField.getName() + ")");
                        } else {
                            console.log("[-] 未找到 ptoken 字段");
                        }
                    } catch (e) {
                        console.log("[-] ptoken 设置失败: " + e);
                    }
                }

                // 4. 调用登录方法 - 使用 overload 明确指定参数类型
                console.log("\n[4/4] 调用登录方法...");

                // 尝试通过 overload 调用
                try {
                    // 方法名 _ 有多个重载，需要明确指定参数类型
                    accountUtils._.overload('com.baidu.netdisk.account.model.AuthBean', 'boolean')(authBean, true);
                    console.log("[+] 登录方法调用成功!");
                } catch (e) {
                    console.log("[-] overload 调用失败: " + e);

                    // 尝试另一个方法（如果存在）
                    try {
                        accountUtils.__.overload('com.baidu.netdisk.account.model.AuthBean')(authBean);
                        console.log("[+] 使用 __ 方法登录成功!");
                    } catch (e2) {
                        console.log("[-] __ 方法也失败: " + e2);

                        // 最后尝试 m1334_ 和 m1335_ (如果 JADX 原始方法名可用)
                        try {
                            accountUtils.m1335_.overload('com.baidu.netdisk.account.model.AuthBean', 'boolean')(authBean, true);
                            console.log("[+] 使用 m1335_ 方法登录成功!");
                        } catch (e3) {
                            console.log("[-] m1335_ 也失败: " + e3);
                            throw e;
                        }
                    }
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
