## SVC02, retire unavailable optional legacy providers

Rebuild SVC01 from ea40f36e7. Current pack-native.sh inputs produce
555421696 bytes, SHA-256
81b0b4b2e405600ec1ca423bfe0c868a8800fd9a3168d332dfb71d0ea0db68f9.
A repeat build matched byte for byte. TWRP readback matched, 3113
entries, 0 unlabeled. Source delta in retired.txt and board.patch.

* HIDL CAS 1.2 (32 bit) lacks cas@1.1. No TV/tuner feature.
* QTI Neural Networks 1.3 (64 bit) lacks neuralnetworks@1.0.
  The old rc also targets a missing stune directory.
* Dolby DMS (64 bit) requires unavailable ICU through the old libxml2.
  The active A17 AIDL effects factory uses audio_effects_config.xml
  without DAP. No Dolby modules were mapped by either audio HAL or
  audioserver. Legacy audio_effects.xml is not the AIDL config.
* Removed those three service executables, rc and HAL fragments.
  The obsolete 32-bit WFD service lacks libminijail and has no init
  entry. Removed the orphan executable and just the wfdhdcp factory
  declarations from the main manifest. No new libraries or policy.
  No substitute providers. No claim of NN acceleration, CAS, Dolby
  processing, protected casting or Widevine playback.

RTC01 boot dff3c09e-ee0b-462b-9348-f8f4a21ede6c. ADB 24.094 s from
recovery reboot, animation done at 13.781 s kernel uptime, boot_completed
action at 13.885179 s, early mounts 3 ms. Slot A success, GPT CRCs match,
user 0 unlocked. Wi-Fi IPv4 and ping 2/2, 41 sensors, Bluetooth ON,
thermal HAL ready, AIDL default audio module, effect factory, MIXER
and ClearKey registered. No human listening test. At 86.10 s zero
standard fingerprint and wfdhdcp requests. Seven services restarting
became four. The remaining retries now expose Widevine CBS_init,
camera provider 2.4, capabilityconfigstore ICU and vndservicemanager
BpBinder errors. Do not equate removal of the WFD request with a
working DRM stack. The VINTF SEPolicy mismatch remains separate.
本地提交 f0f976cdea486d3e821bd5af620b939d47584341
