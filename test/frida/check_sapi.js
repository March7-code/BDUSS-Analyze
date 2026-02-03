/**
 * 检查 sapi_system SharedPreferences
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

            console.log("\n[*] ========== 检查 sapi_system SharedPreferences ==========");

            // 获取 sapi_system SharedPreferences
            var prefs = BaseApplication.getInstance().getSharedPreferences("sapi_system", 0);
            console.log("[+] SharedPreferences: sapi_system");

            // 列出所有键
            var all = prefs.getAll();
            var keys = all.keySet().toArray();
            console.log("[*] 总键数: " + keys.length);

            // 打印所有键
            for (var i = 0; i < keys.length; i++) {
                var key = keys[i];
                var value = all.get(key);
                var valueStr = value ? value.toString() : "null";

                // 截断过长的值
                if (valueStr.length > 50) {
                    valueStr = valueStr.substring(0, 50) + "...";
                }

                console.log("    " + key + " = " + valueStr);
            }

            // 检查 en_current_account (加密的当前账户)
            var enAccount = prefs.getString("en_current_account", null);
            console.log("\n[*] en_current_account: " + (enAccount ? enAccount.substring(0, Math.min(50, enAccount.length)) + "..." : "null"));

            // 检查 current_account (未加密的)
            var account = prefs.getString("current_account", null);
            console.log("[*] current_account: " + (account ? account.substring(0, Math.min(50, account.length)) + "..." : "null"));

            // 检查 en_login_accounts
            var enLogin = prefs.getString("en_login_accounts", null);
            console.log("[*] en_login_accounts: " + (enLogin ? enLogin.substring(0, Math.min(50, enLogin.length)) + "..." : "null"));

            // 检查 globalbaidunetdisk.ini
            console.log("\n[*] ========== 检查 globalbaidunetdisk.ini ==========");
            var netdiskPrefs = BaseApplication.getInstance().getSharedPreferences("globalbaidunetdisk.ini", 0);
            var netdiskAll = netdiskPrefs.getAll();
            var netdiskKeys = netdiskAll.keySet().toArray();

            for (var i = 0; i < netdiskKeys.length; i++) {
                var key = netdiskKeys[i];
                if (key.indexOf("account") !== -1 || key.indexOf("bduss") !== -1 || key.indexOf("stoken") !== -1) {
                    var value = netdiskAll.get(key);
                    console.log("    " + key + " = " + (value ? value.toString().substring(0, 30) + "..." : "null"));
                }
            }

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);
});

console.log("[*] 脚本已加载，等待3秒后执行...");
