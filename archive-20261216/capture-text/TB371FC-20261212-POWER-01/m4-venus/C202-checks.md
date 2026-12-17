# C202 回归检查
只改主机验收，Windows ADB 文本去行末回车，保留 pipefail。verify-cpustats.sh 实测 60s 同 PID 710，CPU 0–7 的 consumer、producer 均增长。电源段独立实测 USB observer online=1，ADC5 4933904 µV，MM8013 Charging，净充 292000 µA。未推算充电器功率。整套压力、人工音频与外设未重跑。
本地提交 aeca9ea5adf31e2c1014126570d1e9fca8da0e92
