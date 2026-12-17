# TB371FC Jelly 外部链接修复｜离线交付

## 当前改动
- 基线：LineageOS Jelly c4f89b818f9912906d8a2a7cac2c467efeb41b3b。本机源文件改动与原始仓逐字核对，jelly-external-link.patch 可从该基线直接应用。
- 无手势、非主框架、服务器重定向及隐私模式中的外部协议请求被消耗，不传回 WebView。
- 有手势、允许打开的外链只发送 browsable VIEW，使用清理后的目标，不复用原 Intent 的 extras、selector 或 component。没有处理程序时保留页面并提示；明确 HTTPS 回退不继承原页面额外请求头。
- 普通 HTTPS 不改变正常加载行为；只调整重定向检查顺序，使检查发生在启动 Activity 之前。
- 调试构建使用独立包名 org.lineageos.jelly.tb371fc.test。独立构建禁用了仅用于生成 Soong 文件的 GenerateBp 插件，不改变实际导航代码；正式集成只使用源码补丁。
- policy-tests.log 为离线 JVM 模拟回归，直接编译 WebClient 的导航分支；覆盖 14 条逻辑测试，但不等于真实 WebView 验收。

## 上机许可与回退
- 没有用户明确许可，不对平板执行安装、升级、ADB 反向端口或刷写。
- 获许可后，先核对设备型号和原 Jelly 版本，再验证独立测试 APK 的包名/签名。不替换系统 Jelly，不设默认浏览器，不改 boot、super 或 vendor。
- 用本地 HTTP 端提供 external-link-smoke.html。普通 URL 测手点；增加 ?auto=1 测脚本自动跳转。不安装任何外链接收 App 即可复现未安装场景。另以真机访问之前报错的百度首页确认实际路径。
- 合格：自动跳转无拉起、无错误页；手点无处理者只提示，当前页面与输入状态还在；普通 HTTPS、返回键及隐私模式符合预期。已安装接手者与合法回退场景另验。
- 回退：只卸载 org.lineageos.jelly.tb371fc.test，保留原 Jelly 的数据和设置。正式集成在独立源码分支应用补丁，并保留上一镜像作回退；不使用调试签名覆盖系统应用。

