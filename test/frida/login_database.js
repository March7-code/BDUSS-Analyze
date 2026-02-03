/**
 * 正确的 BDUSS 登录 - 通过 ContentProvider 持久化到数据库
 * 模拟 AccountUtils.m1335_() 的完整流程
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            console.log("\n[*] ========== 开始数据库登录流程 ==========");

            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");
            var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
            var Intent = Java.use("android.content.Intent");

            // 读取配置
            var config = {
                bduss: "ZBaHc0RjFtYTQ0MVdLSHdJOUhaVnYyOFVYYTQ5bW5hRUtjZTZZUDU5aERJM3BwSUFBQUFBJCQAAAAAAQAAAAEAAABMitugTGRrczk5ODIyMTA1MTYxNTE1NjExNzcxMTI2MDc2MTI2MTU2MTU2MTMxMTI2MTI2MDYxMTI2MDUxMjYwNjE2NjE2MTYxMTYxNjE2MzExMjYwNzYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYx",
                stoken: "005f788ad95cad379e70506eb31602596a382a9feb2dd3196c3a7e00d932a9d8",
                ptoken: "effbf53b47a028bf6579025547c6928b",
                bduid: "1B4163A7C4A82A2637D28160A3819A28",
                username: "123"
            };

            console.log("[1/4] 创建 AuthBean...");
            var authBean = AuthBean.$new();
            authBean.bduss = config.bduss;
            authBean.bduid = config.bduid;
            authBean.passportUname = config.username;
            authBean.stoken = config.stoken;
            authBean.ptoken = config.ptoken;
            console.log("[+] AuthBean 已创建");

            console.log("\n[2/4] 调用 AccountUtils.___(authBean, true)...");
            var accountUtils = AccountUtils._();

            // 使用反射调用 m1335_(AuthBean, boolean)
            var methods = accountUtils.getClass().getDeclaredMethods();
            var loginMethod = null;
            for (var i = 0; i < methods.length; i++) {
                var m = methods[i];
                var paramTypes = m.getParameterTypes();
                if (paramTypes.length === 2 &&
                    paramTypes[0].getName().toString() === "com.baidu.netdisk.account.model.AuthBean" &&
                    paramTypes[1].getName().toString() === "boolean") {
                    loginMethod = m;
                    break;
                }
            }

            if (loginMethod) {
                loginMethod.setAccessible(true);
                var Boolean = Java.use("java.lang.Boolean");
                var args = Java.array('java.lang.Object', [authBean, Boolean.valueOf(true)]);
                loginMethod.invoke(accountUtils, args);
                console.log("[+] 登录方法调用成功!");
            } else {
                console.log("[-] 未找到登录方法");
                return;
            }

            console.log("\n[3/4] 验证数据库内容...");
            var resolver = BaseApplication.getInstance().getContentResolver();
            var Uri = Java.use("android.net.Uri");
            var uri = Uri.parse("content://com.baidu.netdisk.kernel.architecture._.__.account/login");
            var cursor = resolver.query(uri, null, null, null, null);

            if (cursor) {
                console.log("[+] 数据库查询结果:");
                if (cursor.moveToFirst()) {
                    var count = cursor.getCount();
                    console.log("    总记录数: " + count);
                    var idx = 0;
                    do {
                        console.log("    记录 " + (idx++) + ":");
                        console.log("        account_uid: " + cursor.getString(cursor.getColumnIndex("account_uid")));
                        console.log("        account_name: " + cursor.getString(cursor.getColumnIndex("account_name")));
                        console.log("        account_bduss: " + (cursor.getString(cursor.getColumnIndex("account_bduss")) || "").substring(0, 20) + "...");
                        console.log("        is_current_login: " + cursor.getInt(cursor.getColumnIndex("is_current_login")));
                    } while (cursor.moveToNext());
                } else {
                    console.log("    数据库为空!");
                }
                cursor.close();
            }

            console.log("\n[4/4] 验证 AccountUtils 状态...");
            console.log("    ___() [isLogin]: " + accountUtils.___());
            console.log("    ____() [BDUSS]: " + (accountUtils.____() || "").substring(0, 20) + "...");
            console.log("    ______() [BDUID]: " + (accountUtils.______() || ""));

            console.log("\n[+] ========== 完成 ==========");

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);
});

console.log("[*] 脚本已加载，等待3秒后执行...");
