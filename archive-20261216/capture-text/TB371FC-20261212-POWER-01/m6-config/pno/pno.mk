# Opt in only for paired system and vendor engineering builds.
PRODUCT_PACKAGES += TB371FCWifiPno
PRODUCT_COPY_FILES += \
    device/lenovo/tb371fc/wifi/pno/device-config-defaults:$(TARGET_COPY_OUT_SYSTEM)/etc/device-config-defaults
