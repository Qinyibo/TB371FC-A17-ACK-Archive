# TB371FC native A16 torch: fourth offline review

Stand-alone combined patch applies to exact unified ACK 6.18 baseline, includes second and third driver reviews. After the changes, register ON/OFF is not inferred just from the success of two writes. ON requires all target enable bits and common module; OFF requires target clear, and common module clear only when no other channel is active. Unknown OFF latches out enable; ON mismatch runs two-step rollback. Neither state is optical confirmation. This covers generic ACK driver source; no module/boot image is released.

`git apply --check`, exact unified ARM64 object compile using Android clang r596125 and 23 mocked cases passed. Object SHA256 a42f995ac8ffc3ca8f2cab3ec4b26306c9070e380c4b83b8a23432fb8f95889d. No hardware touched.

Still needed before integration: real controller type/subtype and pinout validation on exact SKU, a hardware-backed timeout or explicit independent bounded OFF path, synchronous endpoint and narrowly scoped SELinux/DAC, camera lifecycle arbitration and physical bright/dark verification. Do not advertise or deploy the current dormant HAL as working.