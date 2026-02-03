/**
 * 最终版本 - 从 SharedPreferences 加载到内存 + 发送广播
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            console.log("\n[*] ========== 开始手动加载流程 ==========");

            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");
            var Intent = Java.use("android.content.Intent");

            var accountUtils = AccountUtils._();
            console.log("[+] 获取单例: " + accountUtils);

            // 1. 从 SharedPreferences 读取数据
            console.log("\n[1/3] 从 SharedPreferences 读取数据...");
            var prefs = BaseApplication.getInstance().getSharedPreferences("globalbaidunetdisk.ini", 0);

            var bduss = prefs.getString("account_bduss", null);
            var bduid = prefs.getString("account_uid", null);
            var username = prefs.getString("account_name", null);
            var stoken = prefs.getString("account_stoken", null);
            var ptoken = prefs.getString("account_ptoken", null);

            console.log("[+] SharedPreferences 数据:");
            console.log("    bduss: " + (bduss ? bduss.substring(0, 20) + "..." : "null"));
            console.log("    bduid: " + (bduid || "null"));
            console.log("    username: " + (username || "null"));
            console.log("    stoken: " + (stoken ? stoken.substring(0, 20) + "..." : "null"));
            console.log("    ptoken: " + (ptoken || "null"));

            if (!bduss || !bduid) {
                console.log("[-] SharedPreferences 中缺少必要数据!");
                return;
            }

            // 2. 直接设置 AccountUtils 的字段 (通过反射)
            console.log("\n[2/3] 设置 AccountUtils 字段...");
            var fields = AccountUtils.class.getDeclaredFields();
            var mods = Java.use("java.lang.reflect.Modifier");

            for (var i = 0; i < fields.length; i++) {
                var f = fields[i];
                if (!mods.isStatic(f.getModifiers())) {
                    f.setAccessible(true);
                    var fieldName = f.getName();
                    var fieldType = f.getType().getName();

                    if (fieldType === "java.lang.String" && fieldName.length <= 3) {
                        var value = null;
                        if (fieldName === "k") {  // BDUSS 字段
                            value = bduss;
                        } else if (fieldName === "c") {  // BDUID 字段
                            value = bduid;
                        } else if (fieldName === "b") {  // 用户名字段
                            value = username;
                        } else if (fieldName === "f") {  // stoken 字段
                            value = stoken;
                        } else if (fieldName === "d") {  // ptoken 字段
                            value = ptoken;
                        }

                        if (value !== null) {
                            f.set(accountUtils, value);
                            console.log("    " + fieldName + " = " + (value ? value.toString().substring(0, 20) + "..." : "null"));
                        }
                    }

                    // 设置登录状态标志 z = false (表示已登录)
                    if (fieldName === "z" && f.getType().getName() === "boolean") {
                        f.setBoolean(accountUtils, false);
                        console.log("    " + fieldName + " = false (已登录)");
                    }
                }
            }

            // 3. 验证设置结果
            console.log("\n[*] 验证设置结果:");
            console.log("    ___(): " + accountUtils.___());
            console.log("    ____() [BDUSS]: " + (accountUtils.____() || "").substring(0, 20) + "...");
            console.log("    ______() [BDUID]: " + (accountUtils.______() || ""));

            // 4. 发送登录广播
            console.log("\n[3/3] 发送登录广播...");
            var app = BaseApplication.getInstance();
            var intent = Intent.$new("com.baidu.netdisk.ACTION_LOGIN");
            app.sendBroadcast(intent);
            console.log("[+] 广播已发送");

            console.log("\n[+] ========== 完成 ==========\n");

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);
});

console.log("[*] 脚本已加载，等待3秒后执行...");
