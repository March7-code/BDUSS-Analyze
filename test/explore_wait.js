// 等待应用启动后再附加
Java.perform(function() {
    setTimeout(function() {
        try {
            var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
            var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");

            console.log("\n[*] ========== 探索 AccountUtils ==========");

            // 获取单例
            var instance = AccountUtils._();
            console.log("[+] 单例: " + instance);

            // 列出所有公共方法
            console.log("\n[*] 实例方法列表:");
            var methods = instance.getClass().getDeclaredMethods();
            for (var i = 0; i < methods.length; i++) {
                var m = methods[i];
                var mods = Java.use("java.lang.reflect.Modifier");
                if (mods.isPublic(m.getModifiers())) {
                    var params = m.getParameterTypes();
                    var pstr = [];
                    for (var j = 0; j < params.length; j++) {
                        pstr.push(params[j].getName());
                    }
                    var methodSig = m.getName() + "(" + pstr.join(", ") + ")";
                    if (params.length > 0 && params[0].getName().indexOf("AuthBean") !== -1) {
                        console.log("    >>> " + methodSig);
                    }
                }
            }

            // 测试反射调用
            console.log("\n[*] 测试反射调用:");

            // 创建 AuthBean
            var authBean = AuthBean.$new();
            authBean.bduss = "test_bduss";
            authBean.stoken = "test_stoken";
            authBean.bduid = "test_bduid";
            authBean.passportUname = "test_user";
            authBean.accountType = "0";
            authBean.firstLogin = "0";
            authBean.isBinded = 0;

            // 查找方法并调用
            for (var i = 0; i < methods.length; i++) {
                var m = methods[i];
                var params = m.getParameterTypes();
                if (params.length === 2 &&
                    params[0].getName().indexOf("AuthBean") !== -1 &&
                    params[1].getName() === "boolean") {

                    console.log("    找到方法: " + m.getName());

                    try {
                        m.setAccessible(true);
                        var Boolean = Java.use("java.lang.Boolean");
                        var args = Java.array('java.lang.Object', [
                            authBean,
                            Boolean.valueOf(true)
                        ]);

                        console.log("    调用方法...");
                        m.invoke(instance, args);
                        console.log("    [+] 调用成功!");
                    } catch (e) {
                        console.log("    [-] 调用失败: " + e);
                    }
                }
            }

        } catch (e) {
            console.log("[-] 错误: " + e);
            console.log("[-] 堆栈: " + e.stack);
        }
    }, 3000);  // 等待3秒
});

console.log("[*] 脚本已加载，等待3秒后执行...");
