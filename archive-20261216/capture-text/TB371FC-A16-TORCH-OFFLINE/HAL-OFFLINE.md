# Conditional HAL source: offline only

The Camera3 HAL patch accepts only the exact TB371FC white:torch controller OF node and a dedicated synchronous device/tb371fc_torch_sync endpoint. This endpoint is not present or implemented in the accompanying DT-only candidate/current kernel. The gate stays closed in both. A future backend must synchronously return actual PMIC state or fail, shut off on suspend/removal and retain a bounded safety policy.

Without the endpoint the HAL reports rear flash unavailable, does not touch an LED, and preserves the capture pipeline. False rear AE auto/always flash is removed. No strobe; the normal asynchronous LED brightness file is deliberately not used. Android SELinux and DAC integration still need the canonical device node.

Offline git apply --check passes on ef97d2f. Complete A16 ABI compile succeeded; ELF SHA256 6147098eb4ecc64b5070ae462d9071c523a26938ba9c88abaec04a782efe3c14. Source patch SHA256 da8f67bd8d335da598953701e30dfe0bc738395b29c51b8130e67d194c2a2b9c. The compiled HAL is deliberately excluded from the source ZIP. No physical tablet testing.