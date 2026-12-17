# TB371FC offline packaging handoff

**OFFLINE ONLY. NO FLASH. NOT THE UNIFIED IMAGE.**

- Source: repository integration ref 8cd66fc, kernel built in isolated WSL directory from local ABI baseline plus ACK patches 0012/0013.
- V10 kernel-only diagnostic: the original SHA256 7c590153f7bf149bc44d4d5f05cb81c7a1a681c45f385a19f9f9e106c6bbf7c7 was checked. Only the kernel changed; ramdisk, board FDT, commandline and load offsets remained identical. v2 boot header checksum, padding and 96 MiB length validated after readback. None of this proves bootability.
- The existing V10 boot ramdisk and EROFS media overlay contain 26+16 module entries that passed imported symbol CRC comparison against new Module.symvers. This is ABI evidence, not device validation.
- venus-inputs stages the 9 same-build kernel modules in the existing packer order, plus all 11 versioned firmware parts and checked SHA256SUMS.
- Complete pack still needs a trusted matching UFS board FDT/vendor/input tree and Codec2 service, HEVC-enabled common library and fix4 components from the collaborator run, or their verified rebuild. The V10 diagnostic does NOT enable persistent Codec2 or incorporate other missing integrations.
- No Android device was accessed, no partitions changed, no git edits or push performed.
