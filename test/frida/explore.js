/**
 * 探索 AccountUtils 方法调用方式
 */

Java.perform(function() {
    var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
    var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");

    console.log("[*] ========== 探索 AccountUtils ==========");

    // 获取单例
    var instance = AccountUtils._();
    console.log("[+] 单例: " + instance);

    // 检查 instance 上 _ 的类型
    console.log("[*] instance._ 类型: " + typeof instance._);

    // 尝试不同的调用方式
    console.log("\n[*] 尝试调用方式:")

    // 方式1: instance._
    try {
        console.log("    1. typeof instance._: " + typeof instance._);
        if (typeof instance._ === 'function') {
            console.log("       是函数!");
        }
    } catch (e) {}

    // 方式2: 检查 instance 有哪些方法
    console.log("\n[*] 实例方法列表 (前20个):");
    var methods = instance.getClass().getDeclaredMethods();
    var count = 0;
    for (var i = 0; i < methods.length && count < 20; i++) {
        var m = methods[i];
        var mods = Java.use("java.lang.reflect.Modifier");
        if (mods.isPublic(m.getModifiers())) {
            var params = m.getParameterTypes();
            var pstr = [];
            for (var j = 0; j < params.length; j++) {
                pstr.push(params[j].getName());
            }
            console.log("    " + m.getName() + "(" + pstr.join(", ") + ")");
            count++;
        }
    }

    // 尝试通过反射调用登录方法
    console.log("\n[*] 测试登录方法调用:");

    // 创建测试 AuthBean
    var authBean = AuthBean.$new();
    authBean.bduss = "test_bduss";
    authBean.bduid = "test_bduid";
    authBean.passportUname = "test_user";

    // 查找接受 AuthBean, boolean 的方法
    for (var i = 0; i < methods.length; i++) {
        var m = methods[i];
        var params = m.getParameterTypes();
        if (params.length === 2 &&
            params[0].getName().indexOf("AuthBean") !== -1 &&
            params[1].getName() === "boolean") {
            console.log("    找到登录方法: " + m.getName());

            try {
                m.setAccessible(true);
                // 使用反射调用
                var Boolean = Java.use("java.lang.Boolean");
                var args = Java.array('java.lang.Object', [
                    authBean,
                    Boolean.valueOf(true)
                ]);

                console.log("    尝试调用...");
                m.invoke(instance, args);
                console.log("    [+] 调用成功!");
                return;
            } catch (e) {
                console.log("    [-] 调用失败: " + e);
            }
        }
    }

    console.log("\n[!] 没有找到可调用的登录方法");
});
