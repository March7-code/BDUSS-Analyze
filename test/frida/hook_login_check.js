/**
 * Hook 所有检查登录状态的地方
 * 找出应用实际依赖什么来判断登录
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");

            console.log("\n[*] ========== Hook AccountUtils 登录检查方法 ==========");

            // Hook ___() 方法 - 检查是否登录
            var isLoginMethod = AccountUtils.___;
            if (isLoginMethod) {
                isLoginMethod.implementation = function() {
                    var result = this.___();
                    console.log("[Hook] ___() 被调用，返回: " + result);
                    console.log("    BDUSS: " + (this.____() || "null"));
                    console.log("    BDUID: " + (this.______() || "null"));
                    console.log("    z字段: " + this.__());
                    return result;
                };
                console.log("[+] 已 Hook: ___()");
            }

            // Hook __() 方法 - 检查登录状态标志
            var zMethod = AccountUtils.__;
            if (zMethod.overload) {
                try {
                    zMethod.overload('boolean').implementation = function(z) {
                        console.log("[Hook] __(boolean) 被调用: " + z);
                        return this.__(z);
                    };
                    console.log("[+] 已 Hook: __(boolean)");
                } catch (e) {}
            }

            // 获取当前状态
            console.log("\n[*] 当前状态:");
            console.log("    ___(): " + AccountUtils._().___());
            console.log("    ____() [BDUSS]: " + (AccountUtils._().____() || "null"));
            console.log("    ______() [BDUID]: " + (AccountUtils._().______() || "null"));
            console.log("    __(): " + AccountUtils._().__());

            // 列出所有字段
            console.log("\n[*] AccountUtils 所有字段:");
            var fields = AccountUtils.class.getDeclaredFields();
            var mods = Java.use("java.lang.reflect.Modifier");
            for (var i = 0; i < fields.length; i++) {
                var f = fields[i];
                if (!mods.isStatic(f.getModifiers())) {
                    f.setAccessible(true);
                    var fieldName = f.getName();
                    if (fieldName.length <= 3) {
                        try {
                            var value = f.get(AccountUtils._());
                            console.log("    " + fieldName + " = " + (value ? value.toString().substring(0, 30) : "null"));
                        } catch (e) {
                            console.log("    " + fieldName + " = (无法读取)");
                        }
                    }
                }
            }

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);

    // 也 Hook SharedPreferences 的读取
    setTimeout(function() {
        try {
            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");
            var SharedPreferences = Java.use("android.content.SharedPreferences");
            var Editor = Java.use("android.content.SharedPreferences$Editor");

            console.log("\n[*] ========== Hook SharedPreferences 读取 ==========");

            var prefs = BaseApplication.getInstance().getSharedPreferences("globalbaidunetdisk.ini", 0);

            // Hook getString
            var originalGetString = prefs.getString;
            prefs.getString.implementation = function(key, defaultValue) {
                var result = originalGetString.call(this, key, defaultValue);
                if (key.indexOf("account") !== -1 || key.indexOf("bduss") !== -1 || key.indexOf("stoken") !== -1 || key.indexOf("ptoken") !== -1) {
                    console.log("[Hook] getString('" + key + "') = " + (result ? result.toString().substring(0, 30) + "..." : "null"));
                }
                return result;
            };

            // Hook contains
            var originalContains = prefs.contains;
            prefs.contains.implementation = function(key) {
                var result = originalContains.call(this, key);
                if (key.indexOf("account") !== -1 || key.indexOf("bduss") !== -1) {
                    console.log("[Hook] contains('" + key + "') = " + result);
                }
                return result;
            };

            console.log("[+] 已 Hook SharedPreferences 读取");

            // 触发一次读取
            console.log("\n[*] 触发一次读取检查:");
            console.log("    contains('account_bduss'): " + prefs.contains("account_bduss"));
            console.log("    getString('account_bduss'): " + (prefs.getString("account_bduss", "null") || "null").substring(0, 20) + "...");

        } catch (e) {
            console.log("[-] Hook SharedPreferences 失败: " + e);
        }
    }, 4000);

    console.log("[*] 脚本已加载，等待触发...");
});

console.log("[*] 脚本已加载");
