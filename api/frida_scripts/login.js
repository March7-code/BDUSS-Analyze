// -*- coding: utf-8 -*-
Java.perform(function () {
  try {
    var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
    var AuthBean = Java.use("com.baidu.netdisk.account.model.AuthBean");
    var ActivityThread = Java.use("android.app.ActivityThread");

    var accountUtils = AccountUtils.ln();

    var bdussVal = "__BDUSS__";
    var stokenVal = "__STOKEN__";
    var ptokenVal = "__PTOKEN__";
    var uidVal = "__UID__";
    var usernameVal = "__USERNAME__";

    send({ type: "info", step: "0", message: "start" });

    var authBean = AuthBean.$new();
    authBean.bduss = bdussVal;
    authBean.stoken = stokenVal;
    authBean.bduid = uidVal;
    authBean.phoenixToken = ptokenVal;
    authBean.passportUname = usernameVal || "";
    authBean.osUsername = usernameVal || "";
    authBean.firstLogin = "1";
    authBean.client = "android";

    send({ type: "info", step: "1", message: "authBean created" });

    Java.scheduleOnMainThread(function () {
      try {
        // 尝试 m711_ (只需 AuthBean 参数)
        var loginMethod = accountUtils["m711_"];
        send({ type: "debug", step: "2", methodExists: loginMethod != null });

        if (loginMethod) {
          loginMethod.call(accountUtils, authBean);
          send({ type: "info", step: "3", message: "login called" });
        } else {
          send({ type: "error", step: "2", message: "method not found" });
        }

        Java.use("java.lang.Thread").sleep(1000);

        var isLogin = accountUtils.isLogin();
        var uid = accountUtils.getUid();

        send({ type: "login_done", success: isLogin, uid: uid });

      } catch (e) {
        send({ type: "error", message: e.toString() });
        send({ type: "login_done", success: false });
      }
    });

  } catch (e) {
    send({ type: "error", message: "exception: " + e.toString() });
  }
});
