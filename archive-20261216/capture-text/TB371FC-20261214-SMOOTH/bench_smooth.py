#!/usr/bin/env python3
"""Reproducible local ADB UI smoothness benchmark for TB371FC.

Pure Python 3 stdlib. No `|| true`, no swallowed errors: any non-zero adb exit
aborts the run with a non-zero process exit code.
"""

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

ADB = r"D:\TB371FC\platform-tools\adb.exe"
SERIAL = "TB371FC-UNIT-A"
OUT_DIR = r"D:\capture\TB371FC-20261214-SMOOTH"

PKG = "com.android.settings"
COMPONENT = "com.android.settings/.Settings"

CPU_NODES = {
    "cpu0": "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq",
    "cpu4": "/sys/devices/system/cpu/cpu4/cpufreq/scaling_cur_freq",
    "cpu7": "/sys/devices/system/cpu/cpu7/cpufreq/scaling_cur_freq",
}
GPU_NODE = "/sys/class/devfreq/3d00000.gpu/cur_freq"
MM8013 = {
    "capacity": "/sys/class/power_supply/mm8013/capacity",
    "voltage_now": "/sys/class/power_supply/mm8013/voltage_now",
    "current_now": "/sys/class/power_supply/mm8013/current_now",
    "status": "/sys/class/power_supply/mm8013/status",
}

SWIPE_COUNT = 10
SWIPE_INTERVAL_S = 0.250
SWIPE_DURATION_MS = 120
MID_SWIPE_OFFSET_S = 0.060
IDLE_WAIT_S = 15.0


def adb(*args, timeout=60, serial=SERIAL):
    cmd = [ADB, "-s", serial] + list(args)
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "adb failed (rc=%d): %s\nstdout=%s\nstderr=%s"
            % (proc.returncode, " ".join(cmd), proc.stdout.strip(), proc.stderr.strip())
        )
    if proc.stderr.strip():
        print("[adb stderr] %s" % proc.stderr.strip(), file=sys.stderr)
    return proc.stdout


def sh(cmd, timeout=60, serial=SERIAL):
    return adb("shell", cmd, timeout=timeout, serial=serial)


def read_int_file(path, serial=SERIAL):
    out = sh("cat %s" % path, serial=serial).strip()
    if not re.fullmatch(r"-?\d+", out):
        raise RuntimeError("unexpected content reading %s: %r" % (path, out))
    return int(out)


def read_str_file(path, serial=SERIAL):
    out = sh("cat %s" % path, serial=serial).strip()
    if not out:
        raise RuntimeError("empty content reading %s" % path)
    return out


def read_freqs(serial=SERIAL):
    nodes = dict(CPU_NODES)
    nodes["gpu"] = GPU_NODE
    result = {}
    for name, path in nodes.items():
        result[name] = read_int_file(path, serial=serial)
    return result


def read_mm8013(serial=SERIAL):
    data = {}
    for key, path in MM8013.items():
        raw = read_str_file(path, serial=serial)
        if key == "status":
            data[key] = raw
        else:
            if not re.fullmatch(r"-?\d+", raw):
                raise RuntimeError("unexpected mm8013 %s: %r" % (key, raw))
            data[key] = int(raw)
    return data


def parse_surfaceflinger(text):
    def grab(pattern, what, cast=float):
        m = re.search(pattern, text)
        if not m:
            raise RuntimeError("SurfaceFlinger dump missing %s" % what)
        return cast(m.group(1))

    def grab_bool(pattern, what):
        m = re.search(pattern, text)
        if not m:
            raise RuntimeError("SurfaceFlinger dump missing %s" % what)
        return m.group(1) == "true"

    return {
        "total_missed": grab(r"Total missed frame count:\s*(\d+)", "Total missed frame count", int),
        "hwc_missed": grab(r"HWC missed frame count:\s*(\d+)", "HWC missed frame count", int),
        "gpu_missed": grab(r"GPU missed frame count:\s*(\d+)", "GPU missed frame count", int),
        "usesDeviceComposition": grab_bool(
            r"usesDeviceComposition=(\w+)", "usesDeviceComposition"
        ),
        "usesClientComposition": grab_bool(
            r"usesClientComposition=(\w+)", "usesClientComposition"
        ),
        "vsyncRate": grab(r"activeMode=\{[^}]*vsyncRate=([\d.]+)", "vsyncRate"),
    }


def parse_gfxinfo(text):
    def need(pattern, what):
        m = re.search(pattern, text)
        if not m:
            raise RuntimeError("gfxinfo dump missing %s" % what)
        return m

    total = int(need(r"Total frames rendered:\s*(\d+)", "Total frames rendered").group(1))
    janky = int(need(r"Janky frames:\s*(\d+)", "Janky frames").group(1))
    janky_pct = float(
        need(r"Janky frames:\s*\d+\s*\(([\d.]+)%\)", "Janky frames percentage").group(1)
    )

    def pct(label):
        m = need(
            r"%s percentile:\s*([\d.]+)\s*ms" % label, "%s percentile" % label
        )
        return float(m.group(1))

    return {
        "total_frames": total,
        "janky_frames": janky,
        "janky_pct": janky_pct,
        "p50_ms": pct("50th"),
        "p90_ms": pct("90th"),
        "p95_ms": pct("95th"),
        "p99_ms": pct("99th"),
    }


def summarize(values):
    return {
        "min": min(values),
        "median": int(statistics.median(values)),
        "max": max(values),
        "samples": values,
    }


def run(serial, tag, wake=True):
    print("[1/8] pre-sample SurfaceFlinger counters")
    sf_pre = parse_surfaceflinger(sh("dumpsys SurfaceFlinger", timeout=120, serial=serial))
    mm_pre = read_mm8013(serial=serial)

    if wake:
        print("[2/8] wake screen + unlock")
        sh("input keyevent KEYCODE_WAKEUP", serial=serial)
        time.sleep(0.4)
        sh("input swipe 900 1600 900 400 150", serial=serial)
        time.sleep(0.4)
    else:
        print("[2/8] screen wake skipped (--no-wake)")

    print("[3/8] launch %s" % COMPONENT)
    launch_out = sh("am start -W -n %s" % COMPONENT, timeout=90, serial=serial).strip()
    if "Error" in launch_out or "Exception" in launch_out:
        raise RuntimeError("am start failed: %s" % launch_out)
    time.sleep(1.5)

    print("[4/8] reset gfxinfo")
    sh("dumpsys gfxinfo %s reset" % PKG, timeout=60, serial=serial)

    print("[5/8] %d swipes, sampling freqs mid-swipe" % SWIPE_COUNT)
    samples = {"cpu0": [], "cpu4": [], "cpu7": [], "gpu": []}
    swipe_errors = []

    def do_swipe(index):
        try:
            if index % 2 == 0:
                cmd = "input swipe 900 1600 900 400 %d" % SWIPE_DURATION_MS
            else:
                cmd = "input swipe 900 400 900 1600 %d" % SWIPE_DURATION_MS
            sh(cmd, timeout=30, serial=serial)
        except Exception as exc:  # re-raised on main thread below
            swipe_errors.append(exc)

    for i in range(SWIPE_COUNT):
        worker = threading.Thread(target=do_swipe, args=(i,))
        worker.start()
        time.sleep(MID_SWIPE_OFFSET_S)
        if not swipe_errors:
            snap = read_freqs(serial=serial)
            for key in samples:
                samples[key].append(snap[key])
        worker.join()
        if swipe_errors:
            raise swipe_errors[0]
        time.sleep(SWIPE_INTERVAL_S)

    print("[6/8] read gfxinfo + SurfaceFlinger deltas")
    gfx = parse_gfxinfo(sh("dumpsys gfxinfo %s" % PKG, timeout=60, serial=serial))
    if gfx["total_frames"] <= 0:
        raise RuntimeError("gfxinfo reported 0 frames rendered; benchmark invalid")
    sf_post = parse_surfaceflinger(sh("dumpsys SurfaceFlinger", timeout=120, serial=serial))

    print("[7/8] screen off")
    sh("input keyevent KEYCODE_SLEEP", serial=serial)

    print("[8/8] idle sampling after %.0fs" % IDLE_WAIT_S)
    time.sleep(IDLE_WAIT_S)
    idle_freqs = read_freqs(serial=serial)
    idle_mm = read_mm8013(serial=serial)
    power_dump = sh("dumpsys power", timeout=60, serial=serial)
    m = re.search(r"mWakefulness=(\w+)", power_dump)
    if not m:
        raise RuntimeError("dumpsys power missing mWakefulness")
    wakefulness = m.group(1)

    result = {
        "tag": tag,
        "serial": serial,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "signal_server": "SurfaceFlinger missed frame count (Total/HWC/GPU)",
        "pre_sf_missed": {
            "total": sf_pre["total_missed"],
            "hwc": sf_pre["hwc_missed"],
            "gpu": sf_pre["gpu_missed"],
        },
        "post_sf_missed": {
            "total": sf_post["total_missed"],
            "hwc": sf_post["hwc_missed"],
            "gpu": sf_post["gpu_missed"],
        },
        "sf_missed_delta": {
            "total": sf_post["total_missed"] - sf_pre["total_missed"],
            "hwc": sf_post["hwc_missed"] - sf_pre["hwc_missed"],
            "gpu": sf_post["gpu_missed"] - sf_pre["gpu_missed"],
        },
        "composition": {
            "usesDeviceComposition": sf_post["usesDeviceComposition"],
            "usesClientComposition": sf_post["usesClientComposition"],
            "vsyncRate": sf_post["vsyncRate"],
        },
        "gfxinfo": gfx,
        "swipe_freq_summary": {k: summarize(v) for k, v in samples.items()},
        "idle_freq_15s": idle_freqs,
        "mm8013_pre": mm_pre,
        "mm8013_idle": idle_mm,
        "screen_wakefulness_after": wakefulness,
        "screen_off_verified": wakefulness == "Asleep",
        "swipe_params": {
            "count": SWIPE_COUNT,
            "interval_s": SWIPE_INTERVAL_S,
            "duration_ms": SWIPE_DURATION_MS,
            "mid_swipe_offset_s": MID_SWIPE_OFFSET_S,
            "geometry": "portrait 900,1600 <-> 900,400",
        },
    }

    out_path = os.path.join(OUT_DIR, "%s.json" % tag)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("WROTE %s" % out_path)
    print(json.dumps(
        {
            "gfxinfo": gfx,
            "sf_missed_delta": result["sf_missed_delta"],
            "composition": result["composition"],
            "swipe_freq_max": {k: v["max"] for k, v in result["swipe_freq_summary"].items()},
            "swipe_freq_median": {k: v["median"] for k, v in result["swipe_freq_summary"].items()},
            "idle_freq_15s": idle_freqs,
            "mm8013_idle": idle_mm,
            "screen_off_verified": result["screen_off_verified"],
        },
        indent=2,
    ))
    return result


SYSUI_PKG = "com.android.systemui"
SYSUI_ROUNDS = 8
SYSUI_SWIPE_DOWN = "input swipe 900 40 900 1200 180"
SYSUI_SWIPE_UP = "input swipe 900 1200 900 40 180"
SYSUI_MID_OFFSET_S = 0.060
SYSUI_PAUSE_S = 0.250
SYSUI_IDLE_WAIT_S = 10.0
SYSUI_SAMPLE_ROUNDS = (2, 3, 4, 5)
SYSUI_COMPOSITION_ROUND = 3

CTX_PROPS = (
    "vendor.hwc.drm.enable_color_pipeline",
    "debug.hwui.renderer",
)


def read_freqs_batch(serial=SERIAL):
    """Read cpu0/cpu4/cpu7 + gpu freqs in ONE adb round-trip (fast, mid-swipe)."""
    paths = [CPU_NODES["cpu0"], CPU_NODES["cpu4"], CPU_NODES["cpu7"], GPU_NODE]
    out = sh("cat " + " ".join(paths), timeout=30, serial=serial)
    vals = [ln.strip() for ln in out.strip().splitlines() if ln.strip()]
    if len(vals) != 4 or not all(re.fullmatch(r"-?\d+", v) for v in vals):
        raise RuntimeError("unexpected freq batch output: %r" % out)
    return {
        "cpu0": int(vals[0]),
        "cpu4": int(vals[1]),
        "cpu7": int(vals[2]),
        "gpu": int(vals[3]),
    }


def read_context(serial=SERIAL):
    ctx = {}
    for prop in CTX_PROPS:
        ctx[prop] = sh("getprop %s" % prop, timeout=30, serial=serial).strip()
    ctx["gpu_polling_interval"] = sh(
        "cat /sys/class/devfreq/3d00000.gpu/polling_interval", timeout=30, serial=serial
    ).strip()
    ctx["top_app_latency_sensitive"] = sh(
        "cat /dev/cpuctl/top-app/cpu.uclamp.latency_sensitive", timeout=30, serial=serial
    ).strip()
    return ctx


def run_sysui(serial, tag):
    """Lockscreen-safe SystemUI notification-shade smoothness benchmark."""
    print("[1/8] context + pre-sample SurfaceFlinger counters")
    ctx_pre = read_context(serial=serial)
    sf_pre = parse_surfaceflinger(sh("dumpsys SurfaceFlinger", timeout=120, serial=serial))
    mm_pre = read_mm8013(serial=serial)

    print("[2/8] wake screen (no unlock needed)")
    sh("input keyevent KEYCODE_WAKEUP", serial=serial)
    time.sleep(0.5)

    print("[3/8] reset gfxinfo %s" % SYSUI_PKG)
    sh("dumpsys gfxinfo %s reset" % SYSUI_PKG, timeout=60, serial=serial)

    print("[4/8] %d rounds: shade down + shade up" % SYSUI_ROUNDS)
    samples = {"cpu0": [], "cpu4": [], "cpu7": [], "gpu": []}
    swipe_errors = []
    sf_mid = None

    def do_down_swipe():
        try:
            sh(SYSUI_SWIPE_DOWN, timeout=30, serial=serial)
        except Exception as exc:  # re-raised on main thread below
            swipe_errors.append(exc)

    for i in range(SYSUI_ROUNDS):
        worker = threading.Thread(target=do_down_swipe)
        worker.start()
        time.sleep(SYSUI_MID_OFFSET_S)
        if i in SYSUI_SAMPLE_ROUNDS:
            snap = read_freqs_batch(serial=serial)
            for key in samples:
                samples[key].append(snap[key])
        if i == SYSUI_COMPOSITION_ROUND:
            sf_mid = parse_surfaceflinger(
                sh("dumpsys SurfaceFlinger", timeout=120, serial=serial)
            )
        worker.join()
        if swipe_errors:
            raise swipe_errors[0]
        time.sleep(SYSUI_PAUSE_S)
        sh(SYSUI_SWIPE_UP, timeout=30, serial=serial)
        time.sleep(SYSUI_PAUSE_S)

    if sf_mid is None:
        raise RuntimeError("mid-swipe SurfaceFlinger composition sample missing")
    if len(samples["gpu"]) < len(SYSUI_SAMPLE_ROUNDS):
        raise RuntimeError("insufficient mid-swipe frequency samples")

    print("[5/8] read gfxinfo + SurfaceFlinger deltas")
    gfx = parse_gfxinfo(sh("dumpsys gfxinfo %s" % SYSUI_PKG, timeout=60, serial=serial))
    if gfx["total_frames"] <= 0:
        raise RuntimeError("gfxinfo reported 0 frames rendered; benchmark invalid")
    sf_post = parse_surfaceflinger(sh("dumpsys SurfaceFlinger", timeout=120, serial=serial))

    print("[6/8] screen off immediately")
    sh("input keyevent KEYCODE_SLEEP", serial=serial)

    print("[7/8] idle sampling after %.0fs" % SYSUI_IDLE_WAIT_S)
    time.sleep(SYSUI_IDLE_WAIT_S)
    idle_freqs = read_freqs_batch(serial=serial)
    idle_mm = read_mm8013(serial=serial)
    ctx_post = read_context(serial=serial)
    power_dump = sh("dumpsys power", timeout=60, serial=serial)
    m = re.search(r"mWakefulness=(\w+)", power_dump)
    if not m:
        raise RuntimeError("dumpsys power missing mWakefulness")
    wakefulness = m.group(1)

    result = {
        "tag": tag,
        "mode": "sysui",
        "serial": serial,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "signal_server": "SurfaceFlinger missed frame count (Total/HWC/GPU)",
        "context_pre": ctx_pre,
        "context_post": ctx_post,
        "pre_sf_missed": {
            "total": sf_pre["total_missed"],
            "hwc": sf_pre["hwc_missed"],
            "gpu": sf_pre["gpu_missed"],
        },
        "post_sf_missed": {
            "total": sf_post["total_missed"],
            "hwc": sf_post["hwc_missed"],
            "gpu": sf_post["gpu_missed"],
        },
        "sf_missed_delta": {
            "total": sf_post["total_missed"] - sf_pre["total_missed"],
            "hwc": sf_post["hwc_missed"] - sf_pre["hwc_missed"],
            "gpu": sf_post["gpu_missed"] - sf_pre["gpu_missed"],
        },
        "composition": {
            "usesDeviceComposition_mid_swipe": sf_mid["usesDeviceComposition"],
            "usesClientComposition_mid_swipe": sf_mid["usesClientComposition"],
            "usesDeviceComposition_post": sf_post["usesDeviceComposition"],
            "usesClientComposition_post": sf_post["usesClientComposition"],
            "vsyncRate": sf_post["vsyncRate"],
        },
        "gfxinfo": gfx,
        "swipe_freq_summary": {k: summarize(v) for k, v in samples.items()},
        "idle_freq_10s": idle_freqs,
        "mm8013_pre": mm_pre,
        "mm8013_idle": idle_mm,
        "screen_wakefulness_after": wakefulness,
        "screen_off_verified": wakefulness == "Asleep",
        "swipe_params": {
            "rounds": SYSUI_ROUNDS,
            "duration_ms": 180,
            "pause_s": SYSUI_PAUSE_S,
            "mid_swipe_offset_s": SYSUI_MID_OFFSET_S,
            "sample_rounds": list(SYSUI_SAMPLE_ROUNDS),
            "composition_round": SYSUI_COMPOSITION_ROUND,
            "down": SYSUI_SWIPE_DOWN,
            "up": SYSUI_SWIPE_UP,
        },
    }

    out_path = os.path.join(OUT_DIR, "%s.json" % tag)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("WROTE %s" % out_path)
    print(json.dumps(
        {
            "gfxinfo": gfx,
            "sf_missed_delta": result["sf_missed_delta"],
            "composition": result["composition"],
            "swipe_freq_median": {k: v["median"] for k, v in result["swipe_freq_summary"].items()},
            "idle_freq_10s": idle_freqs,
            "mm8013_idle": idle_mm,
            "screen_off_verified": result["screen_off_verified"],
            "context_post": ctx_post,
        },
        indent=2,
    ))
    return result


def main():
    global ADB, SERIAL
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True, help="output name, written to <tag>.json")
    ap.add_argument("--mode", default="settings", choices=("settings", "sysui"),
                    help="settings = Settings list swipe (needs unlock); "
                         "sysui = lockscreen-safe notification shade swipe")
    ap.add_argument("--serial", default=SERIAL)
    ap.add_argument("--adb", default=ADB)
    ap.add_argument("--no-wake", action="store_true",
                    help="skip wake/unlock (assume screen already on)")
    args = ap.parse_args()

    ADB = args.adb
    SERIAL = args.serial

    if not os.path.isfile(ADB):
        raise RuntimeError("adb not found: %s" % ADB)
    os.makedirs(OUT_DIR, exist_ok=True)

    if args.mode == "sysui":
        run_sysui(args.serial, args.tag)
    else:
        run(args.serial, args.tag, wake=not args.no_wake)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("BENCH FAILED: %s" % exc, file=sys.stderr)
        sys.exit(1)
