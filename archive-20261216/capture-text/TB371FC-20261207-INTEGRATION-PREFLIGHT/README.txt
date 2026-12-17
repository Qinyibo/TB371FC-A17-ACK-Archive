TB371FC / spinel / Android 16 / ACK 6.18.65
Source: 05bc319 (merge 536c0f1)
OFFLINE-VERIFIED CANDIDATE; NOT FLASHED OR LIVE-TESTED.
v3 removes auto-format flags on existing userdata/metadata.
The current device's logical system_a and the full super layout are not part
of this bundle. Keep system_a, system_ext_a, other logical partitions,
userdata, metadata and bootloader/recovery untouched. vendor-ufs.raw is
a logical vendor payload, not a super image.
Boot/DTBO/vendor sizes fit confirmed active-slot-A geometry. Offline
inspection includes boot unpack, EROFS integrity and component readback,
active module ABI, expected DTBO entries and bundle SHA-256.
Current-boot rollback files were read from the device and checked by SHA-256:
separate TB371FC-20261207-CURRENT-ROLLBACK folder.
User reports no PIN. Current KeyMint binary and init match the candidate;
the candidate changes Gatekeeper to the Goodix-supported hardware route.
Existing data is file-encrypted. Live boot and unlocked storage remain
acceptance checks. Do not wipe if the candidate cannot access data.
No flash approval given in this run. Do not treat build output as field-tested.
