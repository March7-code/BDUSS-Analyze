/**
 * 百度网盘 BDUSS 登录脚本 - 完整版
 * 登录后重新从数据库加载数据到内存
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
    // 从数据库重新加载数据到 AccountUtils 内存
    // ============================================

    function reloadAccountData(accountUtils) {
        try {
            console.log("\n[*] ========== 重新加载数据 ==========");

            // 通过反射获取存储对象 y 字段
            var yField = accountUtils.getClass().getDeclaredField("y");
            yField.setAccessible(true);
            var storage = yField.get(accountUtils);

            // 动态查找返回 Cursor 的方法
            var storageMethods = storage.getClass().getDeclaredMethods();
            var cursor = null;

            for (var i = 0; i < storageMethods.length; i++) {
                var m = storageMethods[i];
                var params = m.getParameterTypes();
                var returnType = m.getReturnType().getName();

                // 查找无参数、返回 Cursor 的方法
                if (params.length === 0 && returnType.indexOf("Cursor") !== -1) {
                    console.log("[*] 找到查询方法: " + m.getName());
                    m.setAccessible(true);
                    cursor = m.invoke(storage, null);
                    break;
                }
            }

            if (cursor != null) {
                // 直接调用 cursor 的方法
                var hasData = cursor.moveToFirst();

                if (hasData) {
                    console.log("[+] 从数据库加载数据...");

                    // 动态查找接受 Cursor 参数的私有方法
                    var accountMethods = accountUtils.getClass().getDeclaredMethods();
                    var found = false;

                    for (var i = 0; i < accountMethods.length; i++) {
                        var m = accountMethods[i];
                        var params = m.getParameterTypes();
                        var mods = Java.use("java.lang.reflect.Modifier");

                        if (mods.isPrivate(m.getModifiers()) &&
                            params.length === 1 &&
                            params[0].getName().indexOf("Cursor") !== -1) {
                            console.log("[*] 找到加载方法: " + m.getName());
                            m.setAccessible(true);
                            m.invoke(accountUtils, cursor);
                            found = true;
                            break;
                        }
                    }

                    cursor.close();
                    if (found) {
                        console.log("[+] 数据库加载完成");
                    } else {
                        console.log("[-] 未找到加载方法");
                        return false;
                    }
                } else {
                    cursor.close();
                }
            }

            // 如果数据库没有数据，从 SharedPreferences 加载
            var isLoggedIn = accountUtils.___();
            if (!isLoggedIn) {
                console.log("[*] 数据库无数据，从 SharedPreferences 加载...");

                // 查找无参私有方法 C()
                var accountMethods = accountUtils.getClass().getDeclaredMethods();
                var found = false;

                for (var i = 0; i < accountMethods.length; i++) {
                    var m = accountMethods[i];
                    var params = m.getParameterTypes();
                    var mods = Java.use("java.lang.reflect.Modifier");

                    if (mods.isPrivate(m.getModifiers()) &&
                        params.length === 0 &&
                        m.getName() === "C") {
                        m.setAccessible(true);
                        m.invoke(accountUtils);
                        found = true;
                        break;
                    }
                }

                if (found) {
                    console.log("[+] SharedPreferences 加载完成");
                } else {
                    console.log("[-] 未找到 C() 方法");
                    return false;
                }
            }

            // 验证加载后的数据
            console.log("\n[*] ========== 验证加载结果 ==========");
            console.log("    BDUSS: " + (accountUtils.____() || "null").substring(0, 20) + "...");
            console.log("    BDUID: " + (accountUtils.______() || "null"));
            console.log("    用户名: " + (accountUtils.a() || "null"));
            console.log("    登录状态: " + accountUtils.___());

            return true;
        } catch (e) {
            console.log("[-] 重新加载失败: " + e);
            console.log("[-] 堆栈: " + e.stack);
            return false;
        }
    }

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
                    console.log("[1/5] 获取单例...");
                    var accountUtils = AccountUtils._();
                    console.log("[+] 单例: " + accountUtils);

                    // 2. 创建 AuthBean
                    console.log("\n[2/5] 创建 AuthBean...");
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

                    // 3. 设置 ptoken
                    console.log("\n[3/5] 设置 ptoken...");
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

                    // 4. 调用登录方法
                    console.log("\n[4/5] 调用登录方法...");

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

                    // 5. 重新加载数据到内存
                    console.log("\n[5/5] 重新加载数据到内存...");
                    var reloadSuccess = reloadAccountData(accountUtils);

                    if (reloadSuccess) {
                        console.log("\n[+] ========== 完成 ==========\n");
                        resolve({ success: true, message: "登录成功" });
                    } else {
                        resolve({ success: false, error: "重新加载失败" });
                    }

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
