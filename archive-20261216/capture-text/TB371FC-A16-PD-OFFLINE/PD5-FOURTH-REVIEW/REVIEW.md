# 第四轮离线复审（不部署）
第三轮在发送 Request 时拒绝无硬件限流的端口，但 SNK_NEGOTIATE_CAPABILITIES 会把错误送回等待 Source Capabilities，超时进入 Hard Reset，有可能打断 USB。现在对带 lenovo,fixed-5v-test-only 且没有限流回调的端口，在启动状态机之前拒绝注册。这个拒绝仅针对测试节点，不是 USB 回退的真机证明。
测试属性同时禁止运行时切换 PD 配置，在最后发包前复核实际 RDO 指向的 PDO 是固定 5 V，工作电流和最大电流都不超过 500 mA，且对象索引有效。相同版本源代码通过严格 patch 应用检查，匹配 Android clang r596125 编译 tcpm.o，通过 10 项从实际辅助函数抽出的 C 测试。
此独立补丁替代此前 TCPM 第三轮补丁，不叠加。硬件限流和停吸回路仍未接通，不能上机。旧 PD5 镜像哈希未变，仍禁止启动/刷写。未生成新 boot，未访问平板。
