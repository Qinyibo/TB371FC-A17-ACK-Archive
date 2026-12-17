# Front HI1339 checkpoint

Verified safe user baseline: boot-integrated-v10.img, sha256 7c590153f7bf149bc44d4d5f05cb81c7a1a681c45f385a19f9f9e106c6bbf7c7. Rear system Camera icons cold-opened twice while producing frames; 1080p gallery, FUSE, rear encode and four-amplifier route remain verified. Android temporarily stops advertising Front until a real device enumerates.

Two stock modules OFILM and TXD agree on front I2C address 0x20 (7 bit), a chip ID of 0x1339 at 0x0716, clock 24 MHz, four lanes, 1,984 initial transactions, two 90-transaction RAW10 modes and stream-on/off. Reproduce with decode-hi1339-stock.py. No module variant was selected on physical hardware yet.

V11 front ID-only candidate included CCI1 enabled at boot. ADB did not return in the 110 s test. The front probe module was never insmod'ed and no camera register writes were issued. Primary rollback's 140 s search timed out without a bootloader device. A separate serial/product/slot/bootloader/partition-size checked monitor is waiting to restore v10 when Fastboot is available. No partition except boot_a was changed. Verify restored boot_a hash and boot_completed before further experiments.

Next isolation: v11b is staged ONLY OFFLINE with rails/front node present but CCI1 disabled. The separately built CCI1 overlay loader is opt-in only and checks that compatible/board/id-only conditions match. If the dormant build ever fails boot, isolate regulator additions. If it boots, enable controller only after stable boot and capture the first log; do not use live arbitrary MMIO or bulk bus probes. The compiled hi1339-raw.ko and v12 graph are also OFFLINE ONLY; v12 still enables CCI1 at boot and must not be flashed as-is. A hardware ID and raw stream must pass before modifying the Android camera provider or enabling Front feature again.

Stock identification data and user data stay on this machine.
