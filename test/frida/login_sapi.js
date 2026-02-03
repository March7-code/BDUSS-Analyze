/**
 * 百度网盘 BDUSS 登录脚本 - 使用 SapiContext
 * 这是百度官方的账户管理方式，更简单可靠
 */

Java.perform(function() {
    console.log("[*] ========== 脚本已加载 ==========");

    setTimeout(function() {
        try {
            var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
            var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
            var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

            console.log("[*] ========== 初始化完成 ==========");

            // 获取 SapiContext 单例
            var ctx = SapiContext.getInstance(BaseApplication.getInstance());
            console.log("[+] SapiContext: " + ctx);

            // 检查当前账户
            var currentAccount = ctx.getCurrentAccount();
            if (currentAccount != null) {
                console.log("[*] 当前账户: " + currentAccount.getUsername());
                console.log("[*] 当前 BDUID: " + currentAccount.getUid.value);
                console.log("[*] 当前 BDUSS: " + (currentAccount.getBduss() || "null").substring(0, 20) + "...");
            } else {
                console.log("[*] 当前无登录账户");
            }

        } catch (e) {
            console.log("[-] 初始化失败: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 2000);

    // ============================================
    // 登录函数
    // ============================================

    function loginWithBDUSS(bduss, stoken, ptoken, bduid, username) {
        return new Promise(function(resolve, reject) {
            setTimeout(function() {
                try {
                    console.log("\n[*] ========== 开始登录 (SapiContext) ==========");

                    var SapiContext = Java.use("com.baidu.sapi2.SapiContext");
                    var SapiAccount = Java.use("com.baidu.sapi2.SapiAccount");
                    var BaseApplication = Java.use("com.baidu.netdisk.BaseApplication");

                    var ctx = SapiContext.getInstance(BaseApplication.getInstance());

                    // 创建 SapiAccount
                    console.log("[1/2] 创建 SapiAccount...");
                    var account = SapiAccount.$new();

                    account.uid = bduid;           // BDUID
                    account.username = username;     // 用户名
                    account.bduss = bduss;          // BDUSS
                    account.stoken = stoken;        // stoken
                    account.ptoken = ptoken;        // ptoken
                    account.displayname = username; // 显示名称

                    console.log("[+] SapiAccount 已创建:");
                    console.log("    uid: " + bduid);
                    console.log("    username: " + username);
                    console.log("    bduss: " + bduss.substring(0, 20) + "...");

                    // 设置为当前账户
                    console.log("\n[2/2] 调用 setCurrentAccount...");
                    ctx.setCurrentAccount(account);
                    console.log("[+] setCurrentAccount 调用成功!");

                    // 添加到登录账户列表
                    ctx.addLoginAccount(account);
                    console.log("[+] addLoginAccount 调用成功!");

                    // 验证
                    console.log("\n[*] ========== 验证结果 ==========");
                    var current = ctx.getCurrentAccount();
                    if (current != null) {
                        console.log("[+] 登录成功!");
                        console.log("    用户名: " + current.getUsername.value);
                        console.log("    BDUID: " + current.getUid.value);
                        console.log("    BDUSS: " + (current.getBduss() || "").substring(0, 20) + "...");
                    } else {
                        console.log("[-] 验证失败，currentAccount 为 null");
                    }

                    console.log("\n[+] ========== 完成 ==========\n");
                    resolve({ success: true, message: "登录成功" });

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
