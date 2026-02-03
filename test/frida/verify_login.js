/**
 * 验证登录状态和数据
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

            console.log("\n[*] ========== 验证登录状态 ==========");

            // 获取单例
            var instance = AccountUtils._();
            console.log("[+] 单例: " + instance);

            // 检查登录状态 (___() 方法)
            var isLoggedIn = instance.___();
            console.log("[+] 登录状态 (___()): " + isLoggedIn);

            // 获取 BDUSS
            var bduss = instance.____();
            console.log("[+] BDUSS (____()): " + (bduss || "null"));

            // 获取 BDUID
            var bduid = instance.______();
            console.log("[+] BDUID (______()): " + (bduid || "null"));

            // 获取用户名
            var username = instance.a();
            console.log("[+] 用户名 (a()): " + (username || "null"));

            // 获取昵称
            var nickname = instance.k();
            console.log("[+] 昵称 (k()): " + (nickname || "null"));

            // 检查是否是匿名用户
            var isAnonymous = instance.f();
            console.log("[+] 匿名用户 (f()): " + isAnonymous);

            // 检查数据库中的数据
            console.log("\n[*] ========== 检查数据库 ==========");
            try {
                var storage = instance.y.value;  // 获取存储对象
                console.log("[+] 存储对象: " + storage);

                // 尝试读取数据库
                var cursor = storage.m1437_();
                if (cursor && cursor.moveToFirst()) {
                    console.log("[+] 数据库有账户记录");
                    var dbBduss = cursor.getString(3);
                    var dbUsername = cursor.getString(2);
                    var dbBduid = cursor.getString(1);
                    console.log("    DB BDUSS: " + (dbBduss || "null").substring(0, 20) + "...");
                    console.log("    DB 用户名: " + (dbUsername || "null"));
                    console.log("    DB BDUID: " + (dbBduid || "null"));
                    cursor.close();
                } else {
                    console.log("[-] 数据库无账户记录");
                }
            } catch (e) {
                console.log("[-] 读取数据库失败: " + e);
            }

            // 检查 SharedPreferences
            console.log("\n[*] ========== 检查 SharedPreferences ==========");
            try {
                var prefs = BaseApplication.getInstance().getSharedPreferences("globalbaidunetdisk.ini", 0);
                var prefBduss = prefs.getString("account_bduss", null);
                var prefName = prefs.getString("account_name", null);
                var prefUid = prefs.getString("account_uid", null);
                console.log("[+] Pref BDUSS: " + (prefBduss || "null"));
                console.log("[+] Pref 用户名: " + (prefName || "null"));
                console.log("[+] Pref BDUID: " + (prefUid || "null"));
            } catch (e) {
                console.log("[-] 读取 SharedPreferences 失败: " + e);
            }

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);
});

console.log("[*] 脚本已加载，等待3秒后验证...");
