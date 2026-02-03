/**
 * 获取正确的 ContentProvider URI
 */

Java.perform(function() {
    setTimeout(function() {
        try {
            console.log("\n[*] ========== 获取 ContentProvider 信息 ==========");

            var AccountContract = Java.use("com.baidu.netdisk.account.storage.AccountContract");
            var C_ = AccountContract.C_;

            console.log("[+] AccountContract 信息:");
            console.log("    f932_ (authority): " + AccountContract.f932_);
            console.log("    __ (base URI): " + AccountContract.__);

            // 获取方法
            console.log("\n[+] C_ 类方法:");
            var methods = C_.class.getDeclaredMethods();
            for (var i = 0; i < methods.length; i++) {
                console.log("    " + methods[i].getName());
            }

            // 尝试调用 m1432_()
            try {
                var loginUri = C_.m1432_();
                console.log("\n[+] login URI: " + loginUri);
            } catch (e) {
                console.log("[-] m1432_() 失败: " + e);
            }

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);
});

console.log("[*] 脚本已加载，等待3秒后执行...");
