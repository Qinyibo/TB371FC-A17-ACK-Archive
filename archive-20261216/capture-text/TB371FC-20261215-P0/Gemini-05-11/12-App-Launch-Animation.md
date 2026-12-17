# 12 · 请交叉复核 Android 平板从图标启动应用时的顿挫与疑似错位

你是熟悉 AOSP Launcher3、WM Shell、SurfaceFlinger、RenderEngine 和 DRM/KMS 的独立工程师。请只分析以下用户体验问题。你没有设备或私有仓库访问权。请核实公开上游源码或提交，注明 Android 版本差异。先给能推翻首选解释的一次短实验，避免罗列大量可能性。暂不要求写补丁或操作设备。

## 设备与问题

- Lenovo 小新 Pad Pro 12.7 2023，TB371FC，SM8250-AC / Adreno 650，AOSP 17 QPR2 + ACK 6.18.65，UFS 直启，WR01 boot + UG01 Vendor，主线 MSM/DPU、双 DSI、drm_hwcomposer、minigbm、Mesa。
- 机主主观反馈：点开应用的动画不跟手，顿顿的，似乎还存在位置错位。请把输入后首响应慢、动画进度跳变、图标和窗口空间错位分开判断。不是最近任务横滑，不是 4K 视频卡顿。
- 竖屏时 wm size=1840×2944，density=340，ROTATION_0。SF 报内屏物理 2944×1840 144 Hz，面板自然方向与逻辑方向不同。板级 ro.surface_flinger.primary_display_orientation=ORIENTATION_270。显示模式报告 144 Hz，约 6.94 ms 一周期，不能由此推出每帧实际呈现频率。window_animation_scale=1.0，transition_animation_scale=1.0，animator_duration_scale 查询为 null，未手改倍率。此前同一启动 SF late/early/earlyGl 预算为 8.5 ms。预算与面板周期不同不能单独判错。

## 实验口径与局限

- 2026-12-16 机主允许只打开系统设置。桌面当前页未找到设置图标，实际从 Launcher3 应用抽屉点真实“设置”图标，非 am start。三个回合，输入是 ADB 触摸注入而非人手。无截屏、无私人应用内容。图标可点击控件边界为 [1186,704] 到 [1452,1293]，点击点 (1319,998)。可点击控件含留白和文字，不能拿它的中心或宽高充当图标 drawable 边界。
- 14 秒 Perfetto，android.surfaceflinger.frametimeline、surfaceflinger.layers MODE_ACTIVE、调度、Binder 以外的 input/gfx/view/wm/am、CPU 频率和 DRM vblank。49152 KiB 环形缓冲覆盖 4116480 字节，第一轮开始未保留，直接排除。后两轮有输入与窗口轨迹，但不能保证所有数据源完整。MODE_ACTIVE 的开销未知。另两轮在得到设置焦点后就发了 Home，最早约在点击后 320 ms，因此仅分析从任务 transition leash 第一次出现开始的前 250 ms，不宣称已测完整 500 ms 动画。请指出这些因素会如何干扰结果。
- 窗口几何取自 surfaceflinger_layer 的 screen_bounds 和 transform.dsdx，is_visible=1 是图层可见标记；不代表光学呈现，也不保证每条几何快照恰好对应一次扫描。下方的时间用同条 trace 的纳秒转毫秒。动作时间取匹配窗口中首条注入 DOWN/UP dispatch，多个 input channel 会记录同一事件。还没有确认 Launcher 专属的输入事件 ID。
- SF 表按 PID 586 的实际显示帧、开始时间落在规定窗口、dur>0 筛选。Dropped Frame 是原始记录分类，不能直接换算为物理屏少刷几帧。非零 display_frame_token 关联同次 SF 主线程 composite <token>，present 是该父切片下同名子切片的持续时间。未将大时间窗内所有 drawLayers 强行配给同一帧。

## 第 2 轮 · 设置窗口图层 676，启动 leash 668

首个 DOWN 3910699.587 ms，UP 3910701.376 ms，launching: com.android.settings 3910713.143 ms，leash 首个快照 3910744.286 ms。首个标为可见的设置窗口快照距 UP 127.21 ms，距 leash 首样 84.30 ms。图标的按压反馈或缩放可能早得多，不能把这个差值叫作完整输入延迟。

- 32 条 SF 记录。呈现分类 {'On-time Present': 17, 'Late Present': 4, 'Dropped Frame': 9, 'Early Present': 2}。
- 同批次的 jank_type 分类 {'None': 1, 'SurfaceFlinger GPU Deadline Missed': 4, 'SurfaceFlinger Stuffing': 16, 'Dropped Frame': 9, 'SurfaceFlinger Scheduling': 2}。两套分类不可相加。
- 23 条非零 token，按 ts + dur 估计的相邻呈现最大间隔约 13.89 ms。仍需用真实 present fence / vblank 对照。

```text
相对 leash 首样 ms | 窗口宽 px | 高 px | 中心 X | 中心 Y | scale | alpha
  84.303    195.01    218.18   1284.66   1001.66 0.482690 0.200000
  90.274    231.19    268.31   1270.47   1012.01 0.530270 0.340000
 105.139    275.07    332.52   1252.59   1024.55 0.580320 0.480000
 111.127    332.21    417.80   1228.51   1040.89 0.633990 0.620000
 125.973    503.67    687.77   1157.78   1089.91 0.748390 0.900000
 139.862   1037.74   1574.38   1003.57   1242.62 0.911100 1.000000
 153.742   1180.73   1816.86    987.20   1283.50 0.934120 1.000000
 166.706   1350.72   2104.95    970.35   1332.11 0.955920 1.000000
 181.522   1405.96   2199.88    964.82   1347.90 0.962330 1.000000
 187.494   1455.03   2283.16    960.39   1361.93 0.967440 1.000000
 202.351   1490.63   2344.22    956.66   1372.11 0.971090 1.000000
 208.315   1548.46   2444.33    950.98   1388.64 0.976950 1.000000
 223.166   1598.01   2529.52    945.87   1402.81 0.981580 1.000000
 229.259   1634.23   2591.13    942.30   1413.16 0.984470 1.000000
 244.096   1665.61   2645.04    938.80   1422.14 0.987320 1.000000
```

```text
GPU 超期显示帧 token | composite ms | present 子切片 ms
700911 1.958 1.677200
701114 6.345 6.019100
701311 6.508 6.166600
701860 6.016 5.599600
```

## 第 3 轮 · 设置窗口图层 698，启动 leash 693

首个 DOWN 3914746.424 ms，UP 3914748.093 ms，launching: com.android.settings 3914770.422 ms，leash 首个快照 3914806.801 ms。首个标为可见的设置窗口快照距 UP 128.17 ms，距 leash 首样 69.46 ms。图标的按压反馈或缩放可能早得多，不能把这个差值叫作完整输入延迟。

- 29 条 SF 记录。呈现分类 {'On-time Present': 19, 'Late Present': 3, 'Dropped Frame': 6, 'Early Present': 1}。
- 同批次的 jank_type 分类 {'None': 3, 'SurfaceFlinger GPU Deadline Missed': 3, 'SurfaceFlinger Stuffing': 16, 'Dropped Frame': 6, 'SurfaceFlinger Scheduling': 1}。两套分类不可相加。
- 23 条非零 token，按 ts + dur 估计的相邻呈现最大间隔约 13.89 ms。仍需用真实 present fence / vblank 对照。

```text
相对 leash 首样 ms | 窗口宽 px | 高 px | 中心 X | 中心 Y | scale | alpha
  69.463    171.57    185.86   1294.64    994.96 0.446790 0.080000
  84.296    200.18    224.65   1282.96   1003.13 0.489430 0.220000
  98.183    236.37    276.11   1268.26   1013.48 0.537190 0.360000
 112.065    282.07    342.59   1249.82   1026.55 0.587640 0.500000
 126.131    342.10    433.42   1224.81   1043.72 0.643050 0.640000
 131.921    419.53    553.78   1193.14   1065.86 0.699220 0.780000
 146.802    635.15    901.14   1112.26   1127.51 0.806030 1.000000
 152.760    830.41   1224.40   1049.04   1183.34 0.865910 1.000000
 167.619   1180.73   1816.86    987.20   1283.50 0.934120 1.000000
 173.607   1350.72   2104.95    970.35   1332.11 0.955920 1.000000
 188.448   1455.03   2283.16    960.39   1361.93 0.967440 1.000000
 194.441   1552.09   2450.30    950.62   1389.68 0.977390 1.000000
 208.342   1577.45   2494.53    948.05   1396.93 0.979780 1.000000
 223.183   1618.71   2564.75    943.82   1408.72 0.983420 1.000000
 237.056   1636.81   2596.05    942.05   1413.90 0.984840 1.000000
```

```text
GPU 超期显示帧 token | composite ms | present 子切片 ms
706358 2.513 2.213000
706526 6.650 6.302100
707069 7.361 6.962400
```

## 有哪些线索

第 2 轮设置窗口早期未显示时有一条中心 (1318.03,980.66) 的快照。和点击位置的差异本身不能证明错位。该轮出现了相隔约 13.89 ms 的两条几何快照，宽度 503.67 → 1037.74 px，中心 (1157.78,1089.92) → (1003.57,1242.62)。第 3 轮也出现 830.41 → 1180.73 px 的变化。要区分正常非线性插值、漏采更新、合成错过一帧后的跨步和真实裁剪坐标跳变。

以下是本地 A17 Launcher3 对照源码。还未证明此路径是实机每次过渡实际选中的实现，也不能假设竖屏时 rotationChange 就是 3。请先区分 Shell 接管、常规图标路径和任务栏分支。文件 packages/apps/Launcher3/quickstep/src/com/android/launcher3/QuickstepTransitionManager.java。

```text
213:     public static final long APP_LAUNCH_DURATION = 500;

918:                 mSystemUiProxy.getHomeVisibilityState().getNavbarInsetPosition()};
919:         final AnimatedSurface surface = openingSurfaces.getFirstAppSurface();
920:         final boolean cropToInset = shouldCropToInset(surface);
921:         if (cropToInset) {
922:             // Animate to above the taskbar.
923:             windowTargetBounds.bottom = Math.min(bottomInsetPos[0],

1040:             public void onUpdate(float percent, boolean initOnly) {
1041:                 if (cropToInset && bottomInsetPos[0] != mSystemUiProxy.getHomeVisibilityState()
1042:                         .getNavbarInsetPosition()) {
1043:                     final AnimatedSurface surface = openingSurfaces.getFirstAppSurface();
1044:                     bottomInsetPos[0] = mSystemUiProxy.getHomeVisibilityState()
1045:                             .getNavbarInsetPosition();
1046:                     final Rect bounds = surface != null
1047:                             ? surface.screenSpaceBounds : windowTargetBounds;
1048:                     // Animate to above the taskbar.
1049:                     int bottomLevel = Math.min(bottomInsetPos[0], bounds.bottom);
1050:                     windowTargetBounds.bottom = bottomLevel;
1051: 
1052:                     AnimOpenProperties prop = new AnimOpenProperties(mLauncher.getResources(),
1053:                             windowTargetBounds, launcherIconBounds, v,
1054:                             dragLayerBounds[0], dragLayerBounds[1], hasSplashScreen,
1055:                             floatingView.isDifferentFromAppIcon());

1072:                 float iconWidth = launcherIconBounds.width() * mIconScaleToFitScreen.value;
1073:                 float iconHeight = launcherIconBounds.height() * mIconScaleToFitScreen.value;
1074: 
1075:                 int left = (int) (mCropRectCenterX.value - mCropRectWidth.value / 2);
1076:                 int top = (int) (mCropRectCenterY.value - mCropRectHeight.value / 2);
1077:                 int right = (int) (left + mCropRectWidth.value);
1078:                 int bottom = (int) (top + mCropRectHeight.value);
1079:                 crop.set(left, top, right, bottom);
1080: 
1081:                 final int windowCropWidth = crop.width();
1082:                 final int windowCropHeight = crop.height();
1083:                 if (rotationChange != 0) {
1084:                     Utilities.rotateBounds(crop, mDeviceProfile.getDeviceProperties().getWidthPx(),
1085:                             mDeviceProfile.getDeviceProperties().getHeightPx(), rotationChange);
1086:                 }
1087: 
1088:                 // Scale the size of the icon to match the size of the window crop.
1089:                 float scaleX = iconWidth / windowCropWidth;
1090:                 float scaleY = iconHeight / windowCropHeight;
1091:                 float scale = Math.min(1f, Math.max(scaleX, scaleY));
1092: 
1093:                 float scaledCropWidth = windowCropWidth * scale;
1094:                 float scaledCropHeight = windowCropHeight * scale;
1095:                 float offsetX = (scaledCropWidth - iconWidth) / 2;
1096:                 float offsetY = (scaledCropHeight - iconHeight) / 2;
1097: 
1098:                 // Calculate the window position to match the icon position.
1099:                 tmpRectF.set(launcherIconBounds);
1100:                 tmpRectF.offset(dragLayerBounds[0], dragLayerBounds[1]);
1101:                 tmpRectF.offset(mDx.value, mDy.value);
1102:                 Utilities.scaleRectFAboutCenter(tmpRectF, mIconScaleToFitScreen.value);
1103:                 float windowTransX0 = tmpRectF.left - offsetX - crop.left * scale;
1104:                 float windowTransY0 = tmpRectF.top - offsetY - crop.top * scale;
1105: 
1106:                 // Calculate the icon position.
1107:                 floatingIconBounds.set(launcherIconBounds);
1108:                 floatingIconBounds.offset(mDx.value, mDy.value);
1109:                 Utilities.scaleRectFAboutCenter(floatingIconBounds, mIconScaleToFitScreen.value);
1110:                 floatingIconBounds.left -= offsetX;

1144: 
1145:                         floatingView.update(mIconAlpha.value, floatingIconBounds, percent, 0f,
1146:                                 mWindowRadius.value * scale, true /* isOpening */);
1147:                         builder.setMatrix(matrix)
1148:                                 .setWindowCrop(crop)
1149:                                 .setAlpha(1f - mIconAlpha.value)
1150:                                 .setCornerRadius(mWindowRadius.value)
```

## 只回答有判别力的四个问题

1. 从当前数据能确认什么，不能确认什么？两轮共有的 SurfaceFlinger Stuffing、Dropped Frame、GPU Deadline Missed 是否足以说明用户感受到的不跟手？要怎样排除 MODE_ACTIVE 自身负载和提前 Home 的影响？
2. 如何按同一 input event、task transition、surface/display token 对齐首个点击反馈、FloatingIconView、窗口 leash 的矩阵、crop、alpha、应用首帧、present fence？Launcher 的图标若只画在父图层里，如何用不录屏、不采集私人图标和内容的方法获取真实 drawable 几何？如何把 dragLayer、taskbar inset、屏幕旋转映射到同一逻辑坐标系？
3. 给一轮最短的可证伪复测。区分桌面真实快捷方式与抽屉、冷/热启动。至少一组让动画完整播放到过渡完成，再返回，不用焦点获得作为完成条件。固定方向、刷新率和动画倍率，先轻量时序，再对异常段抓图层。明确如何把多帧在途的 RenderEngine 线程工作与同帧 GPU fence 正确配对。
4. 如果位置曲线连续但呈现断续，优先查哪一个合成或调度点？如果帧准时但图标和窗口中心出现不连续，优先查哪个坐标转换或 inset 更新点？各给一条最小原生修复边界和回归条件，未获证据前不要给补丁。

只做独立分析。不得靠关动画、缩倍率、强锁频、降刷新率或分辨率、禁用 UBWC、全局提频、硬编码坐标、替换桌面或改上游 framework 掩盖问题。输出一页结论，附可核对的公开源码链接，分清事实、假设和反证，不要重复泛泛排查清单。
