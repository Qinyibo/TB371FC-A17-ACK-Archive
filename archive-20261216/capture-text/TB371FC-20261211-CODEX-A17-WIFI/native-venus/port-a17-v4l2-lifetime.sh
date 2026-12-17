#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-venus
work=/var/tmp/tb371fc-a17-venus.SKvCZl
git -C "$work" apply --recount --include=v4l2/V4L2Device.cpp --include=v4l2/include/v4l2_codec2/v4l2/V4L2Device.h "$work/decoder-buffer-lifetime.patch"
python3 - "$work" <<'PY'
from pathlib import Path
import sys

work = Path(sys.argv[1])
source = work / "v4l2/V4L2Decoder.cpp"
header = work / "v4l2/include/v4l2_codec2/v4l2/V4L2Decoder.h"

def replace(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"Expected one occurrence of {old[:120]!r}")
    return text.replace(old, new)

h = header.read_text()
h = replace(h, "    void onError();", "    bool stopQueues();\n    void onError();")
h = replace(h, "    std::map<int32_t, DecodeCB> mPendingDecodeCbs;",
            "    // Keep the input block owned through VIDIOC_DQBUF or stream shutdown.\n"
            "    std::map<int32_t, DecodeRequest> mPendingDecodes;")
header.write_text(h)

s = source.read_text()
start = s.index("    // Streamoff input and output queue.\n", s.index("V4L2Decoder::~V4L2Decoder"))
end = s.index("    if (mInitialEosBuffer)", start)
s = s[:start] + """    if (mDevice && stopQueues()) {
        if (mOutputQueue) mOutputQueue->deallocateBuffers();
        if (mInputQueue) mInputQueue->deallocateBuffers();
    }
    mOutputQueue = nullptr;
    mInputQueue = nullptr;
    mDevice = nullptr;
""" + s[end:]
s = replace(s, "void V4L2Decoder::onError() {", """bool V4L2Decoder::stopQueues() {
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());

    const bool pollingStopped = mDevice->stopPolling();
    const bool inputStopped = !mInputQueue ||
            (!mInputQueue->isStreaming() && !mInputQueue->queuedBuffersCount()) ||
            mInputQueue->streamoff();
    const bool outputStopped = !mOutputQueue ||
            (!mOutputQueue->isStreaming() && !mOutputQueue->queuedBuffersCount()) ||
            mOutputQueue->streamoff();
    if (!pollingStopped || !inputStopped || !outputStopped) {
        ALOGE("Decoder stop failed: poll=%d, input=%d, capture=%d",
              pollingStopped, inputStopped, outputStopped);
        mDevice->closeAfterStreamoffFailure();
        return false;
    }
    return true;
}

void V4L2Decoder::onError() {""")
s = replace(s, "    setState(State::Error);\n    mErrorCb.Run();",
            "    if (mState == State::Error) return;\n\n"
            "    setState(State::Error);\n"
            "    mWeakThisFactory.InvalidateWeakPtrs();\n"
            "    stopQueues();\n"
            "    mErrorCb.Run();")
s = replace(s, """        size_t planeSize = inputBuffer->getPlaneSize(0);
        if (request.buffer->size > planeSize) {
            ALOGE("The input size (%zu) is not enough, we need %zu", planeSize,
                  request.buffer->size);
            onError();
            return;
        }
""", """        const size_t planeSize = inputBuffer->getPlaneSize(0);
        if (request.buffer->offset > planeSize ||
            request.buffer->size > planeSize - request.buffer->offset) {
            ALOGE("Input range exceeds plane: offset=%zu size=%zu capacity=%zu",
                  request.buffer->offset, request.buffer->size, planeSize);
            onError();
            return;
        }
        if (mPendingDecodes.count(bitstreamId)) {
            ALOGE("Input bitstream ID %d is already queued", bitstreamId);
            onError();
            return;
        }
""")
s = replace(s, "mPendingDecodeCbs.insert(std::make_pair(bitstreamId, std::move(request.decodeCb)));",
            "mPendingDecodes.emplace(bitstreamId, std::move(request));")
s = replace(s, """    // Call all pending callbacks.
    for (auto& item : mPendingDecodeCbs) {
        std::move(item.second).Run(VideoDecoder::DecodeStatus::kAborted);
    }
    mPendingDecodeCbs.clear();
    if (mDrainCb) {
        std::move(mDrainCb).Run(VideoDecoder::DecodeStatus::kAborted);
    }

    // Streamoff both V4L2 queues to drop input and output buffers.
    const bool isOutputStreaming = mOutputQueue->isStreaming();
    mDevice->stopPolling();
    mOutputQueue->streamoff();
""", """    const bool isOutputStreaming = mOutputQueue->isStreaming();
    if (!stopQueues()) {
        onError();
        return;
    }

    // The hardware no longer owns the input buffers.
    for (auto& item : mPendingDecodes) {
        std::move(item.second.decodeCb).Run(VideoDecoder::DecodeStatus::kAborted);
    }
    mPendingDecodes.clear();
    if (mDrainCb) {
        std::move(mDrainCb).Run(VideoDecoder::DecodeStatus::kAborted);
    }
""")
s = replace(s, """    mInputQueue->streamoff();

    // Streamon both V4L2 queues.
    mInputQueue->streamon();
    if (isOutputStreaming) {
        mOutputQueue->streamon();
    }
""", """    if (!mInputQueue->streamon() || (isOutputStreaming && !mOutputQueue->streamon())) {
        onError();
        return;
    }
""")
s = replace(s, """        auto it = mPendingDecodeCbs.find(id);
        if (it == mPendingDecodeCbs.end()) {
            ALOGW("Callback is already abandoned.");
            continue;
        }
        std::move(it->second).Run(VideoDecoder::DecodeStatus::kOk);
        mPendingDecodeCbs.erase(it);
""", """        auto it = mPendingDecodes.find(id);
        if (it == mPendingDecodes.end()) {
            ALOGW("No queued decode for bitstream ID %d", id);
            continue;
        }
        auto request = std::move(it->second);
        mPendingDecodes.erase(it);
        std::move(request.decodeCb).Run(VideoDecoder::DecodeStatus::kOk);
""")
s = replace(s, """    if (mOutputQueue->isStreaming()) {
        mOutputQueue->streamoff();
    }
    if (mOutputQueue->allocatedBuffersCount() > 0) {
        mOutputQueue->deallocateBuffers();
    }
""", """    if ((mOutputQueue->isStreaming() || mOutputQueue->queuedBuffersCount()) &&
        !mOutputQueue->streamoff()) {
        return false;
    }
    if (mOutputQueue->allocatedBuffersCount() > 0 && !mOutputQueue->deallocateBuffers()) {
        return false;
    }
""")
source.write_text(s)
PY
git -C "$work" diff --check
git -C "$work" diff -- v4l2 > "$d/0001-v4l2-retain-queued-buffers.patch"
git -C /mnt/aosp17/aosp17-qpr2-work/external/v4l2_codec2 apply --check "$d/0001-v4l2-retain-queued-buffers.patch"
git -C "$work" diff --stat
