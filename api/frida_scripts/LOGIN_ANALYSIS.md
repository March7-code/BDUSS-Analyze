# 百度网盘 Frida 登录分析总结

## 登录流程分析

### 1. 核心登录方法

通过 JADX 反汇编分析，百度网盘的登录主要依靠以下类和方法：

#### AccountUtils (com.baidu.netdisk.account.AccountUtils)
```java
// 单例获取
AccountUtils.ln()

// 核心登录方法 (public)
void m712_(AuthBean authBean, boolean sendBroadcast)

// 内部调用流程：
// m712_ → __(AuthBean) → commit() → 发送登录广播
```

#### AuthBean (com.baidu.netdisk.account.model.AuthBean)
```java
// 所有字段都是 public，直接赋值即可
String bduss;          // 必须
String stoken;         // 必须
String bduid;          // UID
String phoenixToken;   // PTOKEN
String passportUname;  // 用户名
String osUsername;     // 用户名
String firstLogin;     // "1"
String client;         // "android"
```

### 2. Sapi 层登录（次要）

#### SapiContext.setCurrentAccount()
- 用于设置 WebView Cookie
- 调用 SapiUtils.webLogin() 设置 Cookie

但实际测试发现，Cookie 登录不是主要方式，百度网盘主要依赖 AccountUtils。

## 最稳定的登录方法

**使用 AccountUtils.m712_() 方法**

```javascript
var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
var Boolean = Java.use("java.lang.Boolean");

// 获取单例
var accountUtils = AccountUtils.ln();

// 创建 AuthBean
var authBean = AuthBean.$new();
authBean.bduss = bdussVal;
authBean.stoken = stokenVal;
authBean.bduid = uidVal;
authBean.phoenixToken = ptokenVal;
authBean.passportUname = usernameVal;
authBean.osUsername = usernameVal;
authBean.firstLogin = "1";
authBean.client = "android";

// 在主线程调用登录方法
Java.scheduleOnMainThread(function() {
    accountUtils.m712_(authBean, Boolean.TRUE);
});
```

## 必需参数

| 参数 | 说明 | 来源 |
|------|------|------|
| BDUSS | 主认证令牌 | Cookie |
| STOKEN | 会话令牌 | Cookie |
| PTOKEN | Phoenix令牌 | Cookie |
| UID | 用户ID | Cookie 或解析BDUSS |
| USERNAME | 用户名 | 可选 |

## 验证方法

```javascript
// 验证登录状态
var isLogin = accountUtils.isLogin();
var bduss = accountUtils.getBduss();
var uid = accountUtils.getUid();
```

## 关键发现

1. **不需要反射** - AuthBean 和 SapiAccount 的所有字段都是 public
2. **不需要 SapiContext** - 百度网盘主要使用 AccountUtils 管理登录状态
3. **m712_ 是 public 方法** - 可以直接调用，不需要反射
4. **必须在主线程调用** - 使用 Java.scheduleOnMainThread()
