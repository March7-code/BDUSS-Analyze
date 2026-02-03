/**
 * 直接通过 ContentProvider 写入数据库
 * 绕过 AccountUtils 的复杂初始化流程
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            console.log("\n[*] ========== 直接写入数据库 ==========");

            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");
            var ContentValues = Java.use("android.content.ContentValues");
            var Uri = Java.use("android.net.Uri");

            // 账户配置
            var config = {
                bduss: "ZBaHc0RjFtYTQ0MVdLSHdJOUhaVnYyOFVYYTQ5bW5hRUtjZTZZUDU5aERJM3BwSUFBQUFBJCQAAAAAAQAAAAEAAABMitugTGRrczk5ODIyMTA1MTYxNTE1NjExNzcxMTI2MDc2MTI2MTU2MTU2MTMxMTI2MTI2MDYxMTI2MDUxMjYwNjE2NjE2MTYxMTYxNjE2MzExMjYwNzYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYxMTI2MDYxMjYxNjE2NjExNjE2MTYxNTE2NzYxMjYxNzE2MTYxNjE2MTYxMjYxNjE2MTYxNjE2MTYx",
                stoken: "005f788ad95cad379e70506eb31602596a382a9feb2dd3196c3a7e00d932a9d8",
                ptoken: "effbf53b47a028bf6579025547c6928b",
                bduid: "1B4163A7C4A82A2637D28160A3819A28",
                username: "123"
            };

            console.log("[1/3] 准备数据...");
            var resolver = BaseApplication.getInstance().getContentResolver();
            var baseUri = Uri.parse("content://com.baidu.netdisk.account");

            // 先查询是否已有该账户
            console.log("\n[2/3] 查询现有账户...");
            var queryUri = baseUri.buildUpon().appendPath("login").build();
            var cursor = resolver.query(queryUri, null, null, null, null);
            var hasExisting = false;
            if (cursor) {
                hasExisting = cursor.getCount() > 0;
                console.log("    现有记录数: " + cursor.getCount());
                cursor.close();
            }

            // 准备数据
            console.log("\n[3/3] 写入数据库...");
            var Integer = Java.use("java.lang.Integer");
            var values = ContentValues.$new();
            values.put("account_uid", config.bduid);
            values.put("account_name", config.username);
            values.put("account_bduss", config.bduss);
            values.put("account_ptoken", config.ptoken);
            values.put("account_stoken", config.stoken);
            values.put("account_auth", "");
            values.put("account_weakpass", "");
            values.put("account_os_type", Integer.valueOf(0));
            values.put("account_os_sex", "");
            values.put("account_os_headurl", "");
            values.put("account_os_is_binded", Integer.valueOf(0));
            values.put("account_os_username", "");
            values.put("account_type", Integer.valueOf(0));
            values.put("is_first_login", Integer.valueOf(0));
            values.put("is_current_login", Integer.valueOf(1));
            values.put("is_lock_password_enabled", Integer.valueOf(0));
            values.put("lock_password", "");

            var result;
            if (hasExisting) {
                // 更新现有账户，并将其他账户的 is_current_login 设为 0
                console.log("    更新模式...");
                var clearValues = ContentValues.$new();
                clearValues.put("is_current_login", Integer.valueOf(0));
                resolver.update(queryUri, clearValues, null, null);

                var accountUri = baseUri.buildUpon().appendPath(config.bduid).build();
                result = resolver.update(accountUri, values, null, null);
            } else {
                // 插入新账户
                console.log("    插入模式...");
                result = resolver.insert(queryUri, values);
            }

            console.log("[+] 写入结果: " + (result !== null));

            // 验证
            console.log("\n[*] 验证数据...");
            cursor = resolver.query(queryUri, null, null, null, null);
            if (cursor) {
                if (cursor.moveToFirst()) {
                    do {
                        console.log("    account_uid: " + cursor.getString(cursor.getColumnIndex("account_uid")));
                        console.log("    account_name: " + cursor.getString(cursor.getColumnIndex("account_name")));
                        var bduss = cursor.getString(cursor.getColumnIndex("account_bduss"));
                        console.log("    account_bduss: " + (bduss ? bduss.substring(0, 20) + "..." : "null"));
                        console.log("    is_current_login: " + cursor.getInt(cursor.getColumnIndex("is_current_login")));
                    } while (cursor.moveToNext());
                }
                cursor.close();
            }

            console.log("\n[+] 数据库写入完成!");
            console.log("[!] 请重启应用以加载账户数据");

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);
});

console.log("[*] 脚本已加载，等待3秒后执行...");
