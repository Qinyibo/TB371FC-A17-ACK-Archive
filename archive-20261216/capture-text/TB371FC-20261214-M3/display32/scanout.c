// SPDX-License-Identifier: Apache-2.0
// TB371FC lab measurement. No DRM master, modeset, framebuffer or wake request.
#include <drm.h>
#include <drm_mode.h>
#include <err.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#define PANEL "/sys/class/drm/card0-DSI-1/"
static void require_on(void) {
    FILE *fp = fopen(PANEL "dpms", "r");
    char value[16];
    if (!fp) err(1, PANEL "dpms");
    if (!fgets(value, sizeof(value), fp)) errx(1, "unreadable DPMS");
    if (fclose(fp)) err(1, "fclose");
    if (strcmp(value, "On\n") != 0) errx(3, "panel inactive, no scanout sampled");
}

static struct drm_mode_crtc current(int fd, uint32_t id) {
    struct drm_mode_modeinfo scratch = {0};
    // Avoid forced EDID/connector probing (count_modes==0).
    struct drm_mode_get_connector con = {
        .connector_id = id, .count_modes = 1, .modes_ptr = (uintptr_t)&scratch
    };
    if (ioctl(fd, DRM_IOCTL_MODE_GETCONNECTOR, &con)) err(1, "GETCONNECTOR");
    if (con.connector_type != DRM_MODE_CONNECTOR_DSI || !con.encoder_id)
        errx(1, "DSI-1 has no encoder");
    struct drm_mode_get_encoder enc = {.encoder_id = con.encoder_id};
    if (ioctl(fd, DRM_IOCTL_MODE_GETENCODER, &enc)) err(1, "GETENCODER");
    struct drm_mode_crtc crtc = {.crtc_id = enc.crtc_id};
    if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &crtc)) err(1, "GETCRTC");
    if (!crtc.mode_valid || crtc.mode.hdisplay != 2944 || crtc.mode.vdisplay != 1840 ||
        !crtc.mode.htotal || !crtc.mode.vtotal || !crtc.mode.clock ||
        (crtc.mode.flags & (DRM_MODE_FLAG_INTERLACE | DRM_MODE_FLAG_DBLSCAN)))
        errx(1, "invalid active TB371FC mode");
    return crtc;
}

static struct drm_event_crtc_sequence sample(int fd, uint32_t crtc, uint64_t delta) {
    struct drm_crtc_queue_sequence req = {
        .crtc_id = crtc, .flags = DRM_CRTC_SEQUENCE_RELATIVE | DRM_CRTC_SEQUENCE_NEXT_ON_MISS,
        .sequence = delta, .user_data = crtc
    };
    if (ioctl(fd, DRM_IOCTL_CRTC_QUEUE_SEQUENCE, &req)) err(1, "QUEUE_SEQUENCE");
    struct pollfd p = {.fd = fd, .events = POLLIN};
    int rc = poll(&p, 1, 2000);
    if (rc < 0) err(1, "poll");
    if (!rc || p.revents != POLLIN) errx(1, "no sequence event, flags=0x%x", p.revents);
    struct drm_event_crtc_sequence event;
    ssize_t n = read(fd, &event, sizeof(event));
    if (n < 0) err(1, "read vblank");
    if (n != sizeof(event) || event.base.type != DRM_EVENT_CRTC_SEQUENCE ||
        event.base.length != sizeof(event) || event.user_data != crtc ||
        event.sequence < req.sequence || event.time_ns <= 0) errx(1, "invalid vblank event");
    return event;
}

int main(void) {
    require_on();
    uint32_t id;
    FILE *fp = fopen(PANEL "connector_id", "r");
    if (!fp) err(1, PANEL "connector_id");
    if (fscanf(fp, "%u", &id) != 1 || !id) errx(1, "invalid connector id");
    if (fclose(fp)) err(1, "fclose");
    int fd = open("/dev/dri/card0", O_RDONLY | O_CLOEXEC);
    if (fd < 0) err(1, "card0");
    struct drm_mode_crtc a = current(fd, id);
    struct drm_event_crtc_sequence first = sample(fd, a.crtc_id, 1);
    struct drm_event_crtc_sequence last = sample(fd, a.crtc_id, 36);
    struct drm_mode_crtc b = current(fd, id);
    if (close(fd)) err(1, "close DRM");
    require_on();
    if (a.crtc_id != b.crtc_id || memcmp(&a.mode, &b.mode, sizeof(a.mode)) ||
        last.sequence <= first.sequence || last.time_ns <= first.time_ns)
        errx(1, "mode changed or vblank did not advance");
    double mode = 1000.0 * a.mode.clock / a.mode.htotal / a.mode.vtotal;
    double measure = 1e9 * (last.sequence-first.sequence) / (last.time_ns-first.time_ns);
    printf("crtc=%u clock=%u htotal=%u vtotal=%u mode=%.3fHz seq=%llu..%llu elapsed_ns=%lld measured=%.3fHz\n",
        a.crtc_id,a.mode.clock,a.mode.htotal,a.mode.vtotal,mode,
        (unsigned long long)first.sequence,(unsigned long long)last.sequence,
        (long long)(last.time_ns-first.time_ns),measure);
    if (measure < mode * 0.99 || measure > mode * 1.01) errx(2, "mode and scanout differ by >1%%");
    return 0;
}
