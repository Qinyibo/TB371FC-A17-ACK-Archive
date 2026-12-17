#!/usr/bin/env python3
"""Produce the board-routed AIDL Audio HAL source patch without editing AOSP."""

import difflib
from pathlib import Path
import sys


source = Path(sys.argv[1])
inputs = Path(__file__).resolve().parent


def replace(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"Expected one source anchor: {old!r}")
    return text.replace(old, new, 1)


def emit(path, before, after):
    path = path.as_posix()
    lines = difflib.unified_diff(
        before.splitlines(keepends=True), after.splitlines(keepends=True),
        f"a/{path}" if before else "/dev/null", f"b/{path}")
    for line in lines:
        sys.stdout.write(line)
        if not line.endswith("\n"):
            sys.stdout.write("\n\\ No newline at end of file\n")


directory = Path("hardware/interfaces/audio/aidl/default")
path = directory / "Android.bp"
before = (source / path).read_text()
before_library = '''cc_library {
    name: "libaudioserviceexampleimpl",
    defaults: [
'''
after_library = '''soong_config_module_type {
    name: "tb371fc_audio_defaults_type",
    module_type: "cc_defaults",
    config_namespace: "tb371fc_audio",
    bool_variables: ["board_routes"],
    properties: ["cflags", "shared_libs", "srcs"],
}

tb371fc_audio_defaults_type {
    name: "tb371fc_audio_route_defaults",
    soong_config_variables: {
        board_routes: {
            cflags: ["-DTB371FC_PRIMARY_ROUTES"],
            shared_libs: ["libaudioroutev2"],
            srcs: ["primary/PrimaryRoute.cpp"],
        },
    },
}

cc_library {
    name: "libaudioserviceexampleimpl",
    defaults: [
        "tb371fc_audio_route_defaults",
'''
after = replace(before, before_library, after_library)
after = replace(after, '''cc_binary {
    name: "android.hardware.audio.service-aidl.example",
    relative_install_path: "hw",
    defaults: [
''', '''soong_config_module_type {
    name: "tb371fc_audio_service_defaults_type",
    module_type: "cc_defaults",
    config_namespace: "tb371fc_audio",
    bool_variables: ["board_routes"],
    properties: ["stem"],
}

tb371fc_audio_service_defaults_type {
    name: "tb371fc_audio_service_defaults",
    soong_config_variables: {
        board_routes: {
            stem: "android.hardware.audio.service-aidl.tb371fc",
        },
    },
}

cc_binary {
    name: "android.hardware.audio.service-aidl.example",
    relative_install_path: "hw",
    defaults: [
        "tb371fc_audio_service_defaults",
''')
after = replace(after, '''prebuilt_etc {
    name: "android.hardware.audio.service-aidl.xml",
''', '''prebuilt_etc {
    name: "android.hardware.audio.service-aidl.tb371fc.rc",
    src: "android.hardware.audio.service-aidl.tb371fc.rc",
    installable: false,
}

prebuilt_etc {
    name: "android.hardware.audio.service-aidl.xml",
''')
emit(path, before, after)

path = directory / "android.hardware.audio.service-aidl.example.rc"
rc = (source / path).read_text().rstrip("\n") + "\n"
emit(directory / "android.hardware.audio.service-aidl.tb371fc.rc", "", replace(rc,
     'bin/hw/android.hardware.audio.service-aidl.example\n',
     'bin/hw/android.hardware.audio.service-aidl.tb371fc\n'))

path = directory / "apex/com.android.hardware.audio/Android.bp"
before = (source / path).read_text()
after = replace(before, '''        "android.hardware.audio.service-aidl.example.rc",
''', '')
after = replace(after, '''        "audio_eraser_separator_model",
    ],
''', '''        "audio_eraser_separator_model",
    ] + select(soong_config_variable("tb371fc_audio", "board_routes"), {
        "true": ["android.hardware.audio.service-aidl.tb371fc.rc"],
        default: ["android.hardware.audio.service-aidl.example.rc"],
    }),
''')
emit(path, before, after)

path = directory / "apex/com.android.hardware.audio/file_contexts"
before = (source / path).read_text()
after = before.rstrip("\n") + "\n" + (r'/bin/hw/android\.hardware\.audio\.service-aidl\.tb371fc'
                  '             u:object_r:hal_audio_default_exec:s0\n')
emit(path, before, after)

path = directory / "include/core-impl/StreamAlsaNonBlock.h"
before = (source / path).read_text()
after = replace(before, '''    StreamAlsaNonBlock(StreamContext* context, const Metadata& metadata, int readWriteRetries);
''', '''    StreamAlsaNonBlock(StreamContext* context, const Metadata& metadata, int readWriteRetries,
                       bool mirrorStereoToTdm = false);
''')
after = replace(after, '''                                                              const Metadata& metadata);
''', '''                                                              const Metadata& metadata,
                                                              bool mirrorStereoToTdm);
    static constexpr size_t kTdmChunkFrames = 480;
    const bool mMirrorStereoToTdm;
    std::vector<int16_t> mTdmBuffer;
''')
emit(path, before, after)

path = directory / "alsa/StreamAlsaNonBlock.cpp"
before = (source / path).read_text()
after = replace(before, '''                                                                       const Metadata& metadata) {
''', '''                                                                       const Metadata& metadata,
                                                                       bool mirrorStereoToTdm) {
''')
after = replace(after, '''    if (!config) return config;
    config->period_size = context->getBufferSizeInFrames();
    config->period_count = 2;
''', '''    if (!config) return config;
    if (mirrorStereoToTdm) {
        if (kIsInput || config->channels != 2 || config->rate != 48000 ||
            config->format != PCM_FORMAT_S16_LE) {
            LOG(ERROR) << "TB371FC TDM requires 48 kHz stereo S16 input frames";
            return std::nullopt;
        }
        config->channels = 4;
        config->period_size = 1440;
        config->period_count = 4;
    } else {
        config->period_size = context->getBufferSizeInFrames();
        config->period_count = 2;
    }
''')
after = replace(after, '''                                       int readWriteRetries)
    : StreamAlsaBase(context, metadata, readWriteRetries, generatePcmConfig(context, metadata)),
      mExitRequestFd''', '''                                       int readWriteRetries, bool mirrorStereoToTdm)
    : StreamAlsaBase(context, metadata, readWriteRetries,
                     generatePcmConfig(context, metadata, mirrorStereoToTdm)),
      mMirrorStereoToTdm(mirrorStereoToTdm),
      mTdmBuffer(mirrorStereoToTdm ? kTdmChunkFrames * 4 : 0),
      mExitRequestFd''')
after = replace(after, '''                        mConfig->channels);
''', '''                        mMirrorStereoToTdm ? 2 : mConfig->channels);
''')
after = replace(after, '''        } else {
            framesOrError = ::pcm_writei(pcm, bufferPtr, framesRemaining);
        }
''', '''        } else if (mMirrorStereoToTdm) {
            // The four TFA9894 playback slots receive left, right, left, right.
            framesRemaining = std::min(framesRemaining, kTdmChunkFrames);
            for (size_t frame = 0; frame < framesRemaining; ++frame) {
                auto* tdmFrame = mTdmBuffer.data() + frame * 4;
                const auto* stereoFrame = bufferPtr + frame * 2 * sizeof(int16_t);
                memcpy(tdmFrame, stereoFrame, 2 * sizeof(int16_t));
                memcpy(tdmFrame + 2, stereoFrame, 2 * sizeof(int16_t));
            }
            framesOrError = ::pcm_writei(pcm, mTdmBuffer.data(), framesRemaining);
        } else {
            framesOrError = ::pcm_writei(pcm, bufferPtr, framesRemaining);
        }
''')
emit(path, before, after)

path = directory / "include/core-impl/StreamPrimary.h"
before = (source / path).read_text()
after = replace(before, '#include "primary/PrimaryMixer.h"\n', '''#include "primary/PrimaryMixer.h"
#ifdef TB371FC_PRIMARY_ROUTES
#include "../../primary/PrimaryRoute.h"
#endif
''')
after = replace(after, "    DriverStubImpl mStubDriver;\n", '''#ifdef TB371FC_PRIMARY_ROUTES
    ::tb371fc::audio::PrimaryRoute mBoardRoute{mIsInput};
#endif
    DriverStubImpl mStubDriver;
''')
emit(path, before, after)

path = directory / "primary/StreamPrimary.cpp"
before = (source / path).read_text()
after = replace(before, '''    : StreamAlsaNonBlock(context, metadata, 0 /*readWriteRetries*/), mStubDriver(getContext()) {
''', '''    : StreamAlsaNonBlock(context, metadata, 0 /*readWriteRetries*/
#ifdef TB371FC_PRIMARY_ROUTES
                         , !isInput(metadata) /*mirrorStereoToTdm*/
#endif
                         ), mStubDriver(getContext()) {
''')
after = replace(after, '''    return isStubStreamOnWorker() ? mStubDriver.standby() : StreamAlsaNonBlock::standby();
''', '''    if (isStubStreamOnWorker()) return mStubDriver.standby();
    const auto status = StreamAlsaNonBlock::standby();
#ifdef TB371FC_PRIMARY_ROUTES
    const auto routeStatus = mBoardRoute.stop();
    if (status == ::android::OK) return routeStatus;
#endif
    return status;
''')
after = replace(after, '''        StreamAlsaNonBlock::shutdown();  // Close currently opened ALSA devices.
''', '''        StreamAlsaNonBlock::shutdown();  // Close currently opened ALSA devices.
#ifdef TB371FC_PRIMARY_ROUTES
        RETURN_STATUS_IF_ERROR(mBoardRoute.stop());
#endif
''')
after = replace(after, '''    RETURN_STATUS_IF_ERROR(StreamAlsaNonBlock::start());
    return ::android::OK;
''', '''#ifdef TB371FC_PRIMARY_ROUTES
    RETURN_STATUS_IF_ERROR(mBoardRoute.start(mCurrAlsaDeviceId.first, mCurrAlsaDeviceId.second));
    const auto status = StreamAlsaNonBlock::start();
    if (status != ::android::OK) {
        StreamAlsaNonBlock::shutdown();
        mBoardRoute.stop();  // Logs errors with the path name.
    }
    return status;
#else
    return StreamAlsaNonBlock::start();
#endif
''')
after = replace(after, "    mStubDriver.shutdown();\n", '''#ifdef TB371FC_PRIMARY_ROUTES
    mBoardRoute.stop();  // Logs errors with the path name.
#endif
    mStubDriver.shutdown();
''')
emit(path, before, after)

for name in ("PrimaryRoute.h", "PrimaryRoute.cpp"):
    emit(directory / "primary" / name, "", (inputs / name).read_text())

path = Path("system/media/audio_route/Android.bp")
before = (source / path).read_text()
after = replace(before, '''    name: "libaudioroutev2",
    defaults: ["libaudioroute_defaults"],
''', '''    name: "libaudioroutev2",
    defaults: ["libaudioroute_defaults"],
    apex_available: [
        "//apex_available:platform",
        "com.android.hardware.audio",
    ],
''')
emit(path, before, after)
