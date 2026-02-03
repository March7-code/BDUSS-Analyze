/**
 * 百度网盘 AccountUtils 方法枚举脚本
 *
 * 用途：动态枚举 AccountUtils 类的所有方法，帮助找到混淆后的登录方法
 * 使用：frida -U -f com.baidu.netdisk -l enum_methods.js
 */

Java.perform(function() {
    console.log("\n[*] ========== AccountUtils 方法枚举 ==========");

    try {
        var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
        console.log("[+] AccountUtils 类加载成功");

        // 获取所有声明的方法
        var methods = AccountUtils.class.getDeclaredMethods();
        console.log("[+] 总方法数: " + methods.length);
        console.log("");

        // 按类型分组显示方法
        console.log("[*] --- 静态方法 (Static Methods) ---");
        for (var i = 0; i < methods.length; i++) {
            var method = methods[i];
            var modifiers = Java.use("java.lang.reflect.Modifier");
            if (modifiers.isStatic(method.getModifiers())) {
                console.log("    " + method.getName() + " -> " + method.getParameterTypes());
            }
        }

        console.log("");
        console.log("[*] --- 公共方法 (Public Methods) ---");
        for (var i = 0; i < methods.length; i++) {
            var method = methods[i];
            var modifiers = Java.use("java.lang.reflect.Modifier");
            if (modifiers.isPublic(method.getModifiers()) && !modifiers.isStatic(method.getModifiers())) {
                console.log("    " + method.getName() + "()");
            }
        }

        console.log("");
        console.log("[*] --- 私有方法 (Private Methods) ---");
        for (var i = 0; i < methods.length; i++) {
            var method = methods[i];
            var modifiers = Java.use("java.lang.reflect.Modifier");
            if (modifiers.isPrivate(method.getModifiers())) {
                console.log("    " + method.getName() + "()");
            }
        }

        console.log("");
        console.log("[*] --- 可能的登录相关方法 (参数包含 AuthBean) ---");
        for (var i = 0; i < methods.length; i++) {
            var method = methods[i];
            var paramTypes = method.getParameterTypes();
            for (var j = 0; j < paramTypes.length; j++) {
                var paramType = paramTypes[j].getName();
                if (paramType.indexOf("AuthBean") !== -1 || paramType.indexOf("auth") !== -1) {
                    console.log("    " + method.getName() + "(" + paramTypes + ")");
                    break;
                }
            }
        }

        console.log("");
        console.log("[*] --- 重要方法签名 ---");

        // 获取单例方法
        console.log("    [单例方法] 获取 AccountUtils 实例:");
        for (var i = 0; i < methods.length; i++) {
            var method = methods[i];
            var modifiers = Java.use("java.lang.reflect.Modifier");
            if (modifiers.isStatic(method.getModifiers()) &&
                method.getReturnType().getName().indexOf("AccountUtils") !== -1) {
                console.log("        AccountUtils." + method.getName() + "()");
            }
        }

        // 获取登录方法 (参数是 AuthBean)
        console.log("");
        console.log("    [登录方法] 参数包含 AuthBean:");
        for (var i = 0; i < methods.length; i++) {
            var method = methods[i];
            var paramTypes = method.getParameterTypes();
            var returnType = method.getReturnType().getName();

            var hasAuthBean = false;
            for (var j = 0; j < paramTypes.length; j++) {
                if (paramTypes[j].getName().indexOf("AuthBean") !== -1) {
                    hasAuthBean = true;
                    break;
                }
            }

            if (hasAuthBean) {
                var modifiers = Java.use("java.lang.reflect.Modifier");
                var isStatic = modifiers.isStatic(method.getModifiers());
                console.log("        " + (isStatic ? "static " : "") + method.getName() + "(" + paramTypes + ") -> " + returnType);
            }
        }

        // 获取存储相关方法
        console.log("");
        console.log("    [存储方法] 可能是提交账户信息的方法:");
        for (var i = 0; i < methods.length; i++) {
            var method = methods[i];
            var methodName = method.getName();
            var modifiers = Java.use("java.lang.reflect.Modifier");

            if (modifiers.isPrivate(method.getModifiers()) && methodName.length < 5) {
                console.log("        AccountUtils." + methodName + "()");
            }
        }

        // 检查字段
        console.log("");
        console.log("[*] --- 重要字段 ---");
        var fields = AccountUtils.class.getDeclaredFields();
        console.log("    [静态字段] 单例实例:");
        for (var i = 0; i < fields.length; i++) {
            var field = fields[i];
            var modifiers = Java.use("java.lang.reflect.Modifier");
            var fieldType = field.getType().getName();
            if (modifiers.isStatic(field.getModifiers()) &&
                fieldType.indexOf("AccountUtils") !== -1) {
                console.log("        static " + fieldType + " " + field.getName());
            }
        }

        console.log("");
        console.log("[*] ========== 枚举完成 ==========\n");

    } catch (e) {
        console.log("[-] 错误: " + e.stack);
    }
});
