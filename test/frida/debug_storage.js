/**
 * 深度分析存储状态
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

            console.log("\n[*] ========== 深度分析存储状态 ==========");

            // 获取 SharedPreferences
            var prefs = BaseApplication.getInstance().getSharedPreferences("globalbaidunetdisk.ini", 0);
            console.log("\n[1] SharedPreferences 所有键值:");

            var all = prefs.getAll();
            var keys = all.keySet().toArray();
            for (var i = 0; i < keys.length; i++) {
                var key = keys[i];
                var value = all.get(key);
                if (key.indexOf("account") !== -1 || key.indexOf("bduss") !== -1 || key.indexOf("stoken") !== -1 || key.indexOf("ptoken") !== -1) {
                    console.log("    " + key + " = " + (value ? value.toString().substring(0, 30) + "..." : "null"));
                }
            }

            // 检查是否存在 account_bduss
            var hasBduss = prefs.contains("account_bduss");
            console.log("\n[2] contains('account_bduss'): " + hasBduss);

            // 获取 AccountUtils 单例
            var accountUtils = AccountUtils._();
            console.log("\n[3] AccountUtils 单例: " + accountUtils);

            // 检查 y 字段
            try {
                var yField = accountUtils.getClass().getDeclaredField("y");
                yField.setAccessible(true);
                var storage = yField.get(accountUtils);
                console.log("[4] 存储对象 y: " + storage);
                console.log("    y 类型: " + storage.getClass().getName());
            } catch (e) {
                console.log("[-] 获取 y 字段失败: " + e);
            }

            // 检查 z 字段 (登录状态标志)
            try {
                var zField = accountUtils.getClass().getDeclaredField("z");
                zField.setAccessible(true);
                var isLoggedIn = zField.getBoolean(accountUtils);
                console.log("\n[5] 字段 z (登录状态标志): " + isLoggedIn);
            } catch (e) {
                console.log("[-] 获取 z 字段失败: " + e);
            }

            // 检查 k 字段 (BDUSS)
            try {
                var kField = accountUtils.getClass().getDeclaredField("k");
                kField.setAccessible(true);
                var bduss = kField.get(accountUtils);
                console.log("[6] 字段 k (BDUSS): " + (bduss || "null"));
            } catch (e) {
                console.log("[-] 获取 k 字段失败: " + e);
            }

            // 尝试调用 C() 方法从 SharedPreferences 加载
            console.log("\n[7] 尝试手动调用 C() 从 SharedPreferences 加载...");
            try {
                var cMethod = accountUtils.getClass().getDeclaredMethod("C");
                cMethod.setAccessible(true);
                cMethod.invoke(accountUtils);
                console.log("[+] C() 调用成功");

                // 再次检查字段
                var bduss = accountUtils.____();
                console.log("[8] C() 后 BDUSS: " + (bduss || "").substring(0, 20) + "...");
                console.log("[8] C() 后登录状态: " + accountUtils.___());
            } catch (e) {
                console.log("[-] C() 调用失败: " + e);
            }

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);
});

console.log("[*] 脚本已加载，等待3秒后执行...");
