// -*- coding: utf-8 -*-
// Baidu Netdisk Frida RPC - PANPSC fetch module (trigger + read only)
Java.perform(function () {
  try {
    var AccountUtils = Java.use("com.baidu.netdisk.account.AccountUtils");
    var Config = Java.use("com.baidu.netdisk.kernel.architecture.config.____");
    var ActivityThread = Java.use("android.app.ActivityThread");
    var Intent = Java.use("android.content.Intent");
    var Thread = Java.use("java.lang.Thread");

    var context = ActivityThread.currentApplication();
    var prefs = Config.yB();
    var utils = AccountUtils.ln();

    send({
      type: "info",
      step: "0",
      message: "开始获取 PANPSC",
      isLogin: utils.isLogin(),
      bduss: utils.getBduss(),
      uid: utils.getUid(),
      username: utils.getUserName(),
    });

    var oldPansc = prefs.getString("PANPSC_KEY", null);
    send({
      type: "info",
      step: "0",
      message: "当前 PANPSC",
      hasOldPansc: oldPansc != null,
    });

    if (__CLEAR_FIRST__ === 1 && oldPansc != null) {
      try {
        prefs.edit().remove("PANPSC_KEY").apply();
        send({ type: "info", step: "0", message: "已清除旧 PANPSC_KEY（用于测试）" });
      } catch (e) {
        send({ type: "info", step: "0", message: "清除旧 PANPSC_KEY 失败: " + e.toString() });
      }
    }

    var successCount = 0;
    var bduss = utils.getBduss();
    var uid = utils.getUid();

    // 方式1: Intent ACTION_IS_VIP
    if (__USE_METHOD_1__ === 1) {
      try {
        var intent1 = Intent.$new();
        intent1.setClassName("com.baidu.netdisk", "com.baidu.netdisk.account.service.__");
        intent1.setAction("com.baidu.netdisk.vip.ACTION_IS_VIP");
        intent1.putExtra("com.baidu.netdisk.extra.BDUSS", bduss);
        intent1.putExtra("com.baidu.netdisk.extra.UID", uid);
        context.startService(intent1);
        successCount++;
        send({ type: "info", step: "1", message: "方式1: ACTION_IS_VIP 已启动" });
      } catch (e) {
        send({ type: "info", step: "1", message: "方式1失败: " + e.toString() });
      }
    }

    // 方式2: Intent ACTION_GET_EXERCISE_WHEN_PRIVILEGE_CHANGED
    if (__USE_METHOD_2__ === 1) {
      try {
        var intent2 = Intent.$new();
        intent2.setClassName("com.baidu.netdisk", "com.baidu.netdisk.account.service.__");
        intent2.setAction("com.baidu.netdisk.ACTION_GET_EXERCISE_WHEN_PRIVILEGE_CHANGED");
        intent2.putExtra("com.baidu.netdisk.extra.BDUSS", bduss);
        intent2.putExtra("com.baidu.netdisk.extra.UID", uid);
        context.startService(intent2);
        successCount++;
        send({ type: "info", step: "1", message: "方式2: PRIVILEGE_CHANGED 已启动" });
      } catch (e) {
        send({ type: "info", step: "1", message: "方式2失败: " + e.toString() });
      }
    }

    // 方式3: Intent GET_VIP_OVERDUE_MSG
    if (__USE_METHOD_3__ === 1) {
      try {
        var intent3 = Intent.$new();
        intent3.setClassName("com.baidu.netdisk", "com.baidu.netdisk.account.service.__");
        intent3.setAction("com.baidu.netdisk.vip.GET_VIP_OVERDUE_MSG");
        intent3.putExtra("com.baidu.netdisk.extra.BDUSS", bduss);
        intent3.putExtra("com.baidu.netdisk.extra.UID", uid);
        intent3.putExtra("com.baidu.netdisk.vip.extra.VIP_OVERDUE_LAST_MSG_TIME", 0);
        context.startService(intent3);
        successCount++;
        send({ type: "info", step: "1", message: "方式3: GET_VIP_OVERDUE_MSG 已启动" });
      } catch (e) {
        send({ type: "info", step: "1", message: "方式3失败: " + e.toString() });
      }
    }

    send({ type: "info", step: "2", message: "已触发方式数", count: successCount });

    Thread.sleep(__WAIT_MS__);

    var panscValue = prefs.getString("PANPSC_KEY", null);
    if (panscValue != null) {
      send({ type: "success", message: "PANPSC 已获取", pansc: panscValue });
    } else {
      send({ type: "info", message: "PANPSC 未获取到" });
    }

    send({ type: "pansc_done", pansc: panscValue });
  } catch (e) {
    send({ type: "error", message: e.toString() + "\n" + e.stack });
  }
});
