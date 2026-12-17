# TB371FC · WebView 修复与 32 位残留普查

2026-12-14，Boot 20 + Vendor 21，AOSP 17 QPR2。设备只有用户 0。只对当前已安装的 com.android.webview 使用原有 base.apk 执行一次标准保留数据重装。未卸载应用，未清除应用数据或缓存，未手改包管理记录，未更新其他 APK。系统在更新提供方时会结束使用该提供方的进程。

## WebView 前后对照

|项目|重装前|重装后|
|---|---|---|
|版本 / build|149.0.7827.5 / 782700501|相同|
|UID|10001|10001|
|主 ABI|armeabi-v7a|arm64-v8a|
|次 ABI|arm64-v8a|null|
|cpuAbiOverride|null|null|
|Jelly|网页渲染子进程无法启动|native_webview_zygote 与隔离渲染进程已运行，页面树显示“百度一下”和“使用百度前必读”|

- 重装前后 APK 均为 209,714,468 字节，SHA-256 为 `cdc80ad00222a21812e93482e987e7baa137d1c8785e277a893123d3db2e0b2f`。
- Android 包管理器报告的签名摘要前后一致，`A40DA80A59D170CAA950CF15C18C454D47A39B26989D8B640ECD745BA71BF5DC`。
- 同机 Android HTTPS 测试访问 www.baidu.com 得到 HTTP 200 与 HTML。重装前存在 Error connecting to zygote 和 No such file or directory。以上结论仅针对 Jelly 公开测试页和 WebView 渲染，不证明 Wi-Fi 休眠唤醒正常。

## 只读盘点

|类别|结果|
|---|---|
|有 64 位库但主 ABI 为 armeabi-v7a|当前启用包 0 个。重装前唯一命中的是 com.android.webview。|
|仅含 32 位标准 JNI 库|当前安装应用 0 个。其余未与安装路径匹配的 APK 中也为 0。|
|*/oat/arm|0 处，0 KiB|
|*/dalvik-cache/arm|1 处，`/data/dalvik-cache/arm`，du -sk 占用 36 KiB，du -bs 逻辑大小 33,820 字节。|

目录中唯一文件为 `/data/dalvik-cache/arm/vendor@app@<EMAIL>@classes.vdex`，逻辑大小 30,368 字节，已分配 32 KiB。文件大小已经包含在目录总量里。保留原状。

另有 1 条隐藏系统包记录为 `com.android.webview`，路径 `/system/product/app/webview`，主 ABI 仍为 armeabi-v7a，次 ABI 为 arm64-v8a。它是预装底包，当前使用的是已更新的 64 位版本。未修改只读系统分区。

## 范围与方法

- 读取 PackageManager 的 146 个已安装包、主次 ABI 及所有生效 APK 路径。全部有包管理记录。按包合并 base 和 split，实际共 146 个 APK 路径，其中 7 个位于 /data。
- 检查 APK ZIP 目录中的标准 `lib/<ABI>/*.so`。9 个包仅含 arm64-v8a，2 个包同时含 ARM64 和 ARM32，135 个包无这类条目。无条目不代表没有外置原生库。
- 在 /data 同一文件系统上只读查找 APK 及上述两类目录，不跟随符号链接。原始路径 73 条，/data/user/0 与 /data/data 的绑定别名去重后 58 个 APK。其中额外 51 个不在当前安装路径集合中，42 个仅见 ARM64，6 个双 ABI，3 个没有标准 JNI 条目。不将它们自动定性为废弃或可删除文件。
- 不解析私有资源中的嵌套载荷或运行时下载代码。没有读取浏览记录，不将应用列表或安装随机路径上传到远端。
