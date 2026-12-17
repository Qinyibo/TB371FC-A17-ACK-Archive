#include <errno.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#ifndef V4L2_PIX_FMT_P010
#define V4L2_PIX_FMT_P010 v4l2_fourcc('P', '0', '1', '0')
#endif
#ifndef V4L2_PIX_FMT_QC10C
#define V4L2_PIX_FMT_QC10C v4l2_fourcc('Q', '1', '0', 'C')
#endif
#ifndef V4L2_PIX_FMT_QC08C
#define V4L2_PIX_FMT_QC08C v4l2_fourcc('Q', '0', '8', 'C')
#endif

static void fourcc_str(uint32_t f, char out[5]) {
    out[0] = (char)(f & 0xff);
    out[1] = (char)((f >> 8) & 0xff);
    out[2] = (char)((f >> 16) & 0xff);
    out[3] = (char)((f >> 24) & 0xff);
    out[4] = '\0';
}

static uint32_t parse_fourcc(const char *s) {
    if (strcmp(s, "P010") == 0) return V4L2_PIX_FMT_P010;
    if (strcmp(s, "QC10C") == 0) return V4L2_PIX_FMT_QC10C;
    if (strcmp(s, "NV12") == 0) return V4L2_PIX_FMT_NV12;
    if (strcmp(s, "QC08C") == 0) return V4L2_PIX_FMT_QC08C;
    fprintf(stderr, "Unknown pixfmt: %s\n", s);
    exit(2);
}

/* Split Annex-B HEVC stream into Access Units (each starting at VPS/SPS/PPS/IDR/TRAIL) */
typedef struct {
    const uint8_t *ptr;
    size_t len;
} Chunk;

static int find_start_code(const uint8_t *buf, size_t len, size_t from, size_t *sc_len) {
    for (size_t i = from; i + 3 < len; i++) {
        if (buf[i] == 0 && buf[i+1] == 0 && buf[i+2] == 1) {
            *sc_len = 3;
            return (int)i;
        }
        if (i + 4 < len && buf[i] == 0 && buf[i+1] == 0 && buf[i+2] == 0 && buf[i+3] == 1) {
            *sc_len = 4;
            return (int)i;
        }
    }
    return -1;
}

static int split_hevc_aus(const uint8_t *buf, size_t len, Chunk *out, int max_chunks) {
    int n = 0;
    size_t pos = 0, sc_len = 0;
    int first = find_start_code(buf, len, 0, &sc_len);
    if (first < 0) return 0;
    size_t au_start = (size_t)first;
    int has_vcl = 0;
    pos = (size_t)first + sc_len;
    while (pos < len) {
        size_t next_sc_len = 0;
        int next = find_start_code(buf, len, pos, &next_sc_len);
        uint8_t nal_type = (buf[pos] >> 1) & 0x3f;
        int is_vcl = (nal_type <= 31);
        if (is_vcl) {
            /* Check first_slice_segment_in_pic_flag (MSB of byte after 2-byte NAL header) */
            int first_slice = (pos + 2 < len) ? ((buf[pos + 2] & 0x80) != 0) : 1;
            if (has_vcl && first_slice && n < max_chunks) {
                /* Close previous AU at this NAL's start code */
                size_t cur_sc_pos = pos - sc_len;
                out[n].ptr = buf + au_start;
                out[n].len = cur_sc_pos - au_start;
                n++;
                au_start = cur_sc_pos;
            }
            has_vcl = 1;
        } else if (has_vcl && (nal_type == 32 || nal_type == 33 || nal_type == 34 || nal_type == 35)) {
            size_t cur_sc_pos = pos - sc_len;
            if (n < max_chunks) {
                out[n].ptr = buf + au_start;
                out[n].len = cur_sc_pos - au_start;
                n++;
            }
            au_start = cur_sc_pos;
            has_vcl = 0;
        }
        if (next < 0) break;
        sc_len = next_sc_len;
        pos = (size_t)next + next_sc_len;
    }
    if (au_start < len && n < max_chunks) {
        out[n].ptr = buf + au_start;
        out[n].len = len - au_start;
        n++;
    }
    return n;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s <hevc_file> <P010|QC10C|NV12>\n", argv[0]);
        return 2;
    }
    const char *path = argv[1];
    uint32_t target_fmt = parse_fourcc(argv[2]);

    FILE *fp = fopen(path, "rb");
    if (!fp) { perror("fopen"); return 1; }
    fseek(fp, 0, SEEK_END);
    size_t fsz = (size_t)ftell(fp);
    fseek(fp, 0, SEEK_SET);
    uint8_t *filebuf = malloc(fsz);
    if (!filebuf || fread(filebuf, 1, fsz, fp) != fsz) { perror("fread"); return 1; }
    fclose(fp);

    Chunk chunks[256];
    int n_chunks = split_hevc_aus(filebuf, fsz, chunks, 256);
    printf("Loaded %s (%zu bytes), split into %d AUs\n", path, fsz, n_chunks);
    if (n_chunks <= 0) { fprintf(stderr, "No HEVC AUs found\n"); return 1; }

    int fd = open("/dev/video0", O_RDWR | O_NONBLOCK);
    if (fd < 0) { perror("open /dev/video0"); return 1; }

    struct v4l2_capability cap;
    memset(&cap, 0, sizeof(cap));
    if (ioctl(fd, VIDIOC_QUERYCAP, &cap) < 0) { perror("QUERYCAP"); return 1; }
    printf("Device: %s (driver=%s)\n", cap.card, cap.driver);

    struct v4l2_event_subscription sub;
    memset(&sub, 0, sizeof(sub));
    sub.type = V4L2_EVENT_SOURCE_CHANGE;
    if (ioctl(fd, VIDIOC_SUBSCRIBE_EVENT, &sub) < 0) { perror("SUBSCRIBE SOURCE_CHANGE"); return 1; }
    memset(&sub, 0, sizeof(sub));
    sub.type = V4L2_EVENT_EOS;
    if (ioctl(fd, VIDIOC_SUBSCRIBE_EVENT, &sub) < 0) { perror("SUBSCRIBE EOS"); return 1; }

    /* Set OUTPUT_MPLANE = HEVC */
    struct v4l2_format ofmt;
    memset(&ofmt, 0, sizeof(ofmt));
    ofmt.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
    ofmt.fmt.pix_mp.pixelformat = V4L2_PIX_FMT_HEVC;
    ofmt.fmt.pix_mp.width = 3840;
    ofmt.fmt.pix_mp.height = 2160;
    ofmt.fmt.pix_mp.num_planes = 1;
    ofmt.fmt.pix_mp.plane_fmt[0].sizeimage = 2 * 1024 * 1024;
    if (ioctl(fd, VIDIOC_S_FMT, &ofmt) < 0) { perror("S_FMT OUTPUT"); return 1; }

    struct v4l2_requestbuffers req;
    memset(&req, 0, sizeof(req));
    req.count = 4;
    req.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
    req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &req) < 0) { perror("REQBUFS OUTPUT"); return 1; }

    void *out_map[8] = {0};
    size_t out_len[8] = {0};
    for (uint32_t i = 0; i < req.count; i++) {
        struct v4l2_buffer b;
        struct v4l2_plane pl[1];
        memset(&b, 0, sizeof(b));
        memset(pl, 0, sizeof(pl));
        b.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
        b.memory = V4L2_MEMORY_MMAP;
        b.index = i;
        b.m.planes = pl;
        b.length = 1;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) { perror("QUERYBUF OUTPUT"); return 1; }
        out_len[i] = pl[0].length;
        out_map[i] = mmap(NULL, pl[0].length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, pl[0].m.mem_offset);
        if (out_map[i] == MAP_FAILED) { perror("mmap OUTPUT"); return 1; }
    }

    int next_au = 0;
    for (uint32_t i = 0; i < req.count && next_au < n_chunks; i++, next_au++) {
        memcpy(out_map[i], chunks[next_au].ptr, chunks[next_au].len);
        struct v4l2_buffer b;
        struct v4l2_plane pl[1];
        memset(&b, 0, sizeof(b));
        memset(pl, 0, sizeof(pl));
        b.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
        b.memory = V4L2_MEMORY_MMAP;
        b.index = i;
        b.m.planes = pl;
        b.length = 1;
        pl[0].bytesused = (uint32_t)chunks[next_au].len;
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) { perror("QBUF OUTPUT init"); return 1; }
    }

    enum v4l2_buf_type otype = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
    if (ioctl(fd, VIDIOC_STREAMON, &otype) < 0) { perror("STREAMON OUTPUT"); return 1; }

    /* Wait for V4L2_EVENT_SOURCE_CHANGE */
    int got_src_change = 0;
    for (int iter = 0; iter < 50 && !got_src_change; iter++) {
        struct pollfd pfd = { .fd = fd, .events = POLLPRI | POLLOUT | POLLERR };
        int pr = poll(&pfd, 1, 200);
        if (pr > 0 && (pfd.revents & POLLPRI)) {
            struct v4l2_event ev;
            memset(&ev, 0, sizeof(ev));
            if (ioctl(fd, VIDIOC_DQEVENT, &ev) == 0 && ev.type == V4L2_EVENT_SOURCE_CHANGE) {
                printf("EVENT: V4L2_EVENT_SOURCE_CHANGE (changes=0x%x)\n", ev.u.src_change.changes);
                got_src_change = 1;
                break;
            }
        }
        if (pr > 0 && (pfd.revents & POLLOUT) && next_au < n_chunks) {
            struct v4l2_buffer b;
            struct v4l2_plane pl[1];
            memset(&b, 0, sizeof(b));
            memset(pl, 0, sizeof(pl));
            b.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
            b.memory = V4L2_MEMORY_MMAP;
            b.m.planes = pl;
            b.length = 1;
            if (ioctl(fd, VIDIOC_DQBUF, &b) == 0) {
                memcpy(out_map[b.index], chunks[next_au].ptr, chunks[next_au].len);
                pl[0].bytesused = (uint32_t)chunks[next_au].len;
                ioctl(fd, VIDIOC_QBUF, &b);
                next_au++;
            }
        }
    }
    if (!got_src_change) {
        fprintf(stderr, "FAIL: timed out waiting for V4L2_EVENT_SOURCE_CHANGE\n");
        return 1;
    }

    /* Enumerate CAPTURE formats AFTER source change (bit_depth is now known!) */
    printf("ENUM_FMT CAPTURE_MPLANE (post source-change):\n");
    for (uint32_t idx = 0; ; idx++) {
        struct v4l2_fmtdesc fdsc;
        memset(&fdsc, 0, sizeof(fdsc));
        fdsc.index = idx;
        fdsc.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
        if (ioctl(fd, VIDIOC_ENUM_FMT, &fdsc) < 0) break;
        char fc[5];
        fourcc_str(fdsc.pixelformat, fc);
        printf("  [%u] fourcc=%s (0x%08x) desc=%s\n", idx, fc, fdsc.pixelformat, fdsc.description);
    }

    struct v4l2_format cfmt;
    memset(&cfmt, 0, sizeof(cfmt));
    cfmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
    if (ioctl(fd, VIDIOC_G_FMT, &cfmt) < 0) { perror("G_FMT CAPTURE"); return 1; }
    char def_fc[5];
    fourcc_str(cfmt.fmt.pix_mp.pixelformat, def_fc);
    printf("G_FMT default CAPTURE: %ux%u fourcc=%s num_planes=%u bpl=%u size=%u colorspace=%u xfer=%u ycbcr=%u\n",
           cfmt.fmt.pix_mp.width, cfmt.fmt.pix_mp.height, def_fc,
           cfmt.fmt.pix_mp.num_planes,
           cfmt.fmt.pix_mp.plane_fmt[0].bytesperline,
           cfmt.fmt.pix_mp.plane_fmt[0].sizeimage,
           cfmt.fmt.pix_mp.colorspace, cfmt.fmt.pix_mp.xfer_func, cfmt.fmt.pix_mp.ycbcr_enc);

    /* Now request target_fmt */
    cfmt.fmt.pix_mp.pixelformat = target_fmt;
    int sret = ioctl(fd, VIDIOC_S_FMT, &cfmt);
    char req_fc[5], got_fc[5];
    fourcc_str(target_fmt, req_fc);
    fourcc_str(cfmt.fmt.pix_mp.pixelformat, got_fc);
    printf("S_FMT CAPTURE req=%s -> ret=%d (errno=%d) got=%s %ux%u bpl=%u size=%u\n",
           req_fc, sret, sret < 0 ? errno : 0, got_fc,
           cfmt.fmt.pix_mp.width, cfmt.fmt.pix_mp.height,
           cfmt.fmt.pix_mp.plane_fmt[0].bytesperline,
           cfmt.fmt.pix_mp.plane_fmt[0].sizeimage);
    if (sret < 0 || cfmt.fmt.pix_mp.pixelformat != target_fmt) {
        fprintf(stderr, "FAIL: CAPTURE S_FMT did not accept %s (got %s)\n", req_fc, got_fc);
        return 3;
    }

    struct v4l2_control ctrl = { .id = V4L2_CID_MIN_BUFFERS_FOR_CAPTURE, .value = 0 };
    ioctl(fd, VIDIOC_G_CTRL, &ctrl);
    uint32_t cap_cnt = (ctrl.value > 0 ? (uint32_t)ctrl.value : 4) + 2;
    if (cap_cnt > 32) cap_cnt = 32;

    struct v4l2_requestbuffers creq;
    memset(&creq, 0, sizeof(creq));
    creq.count = cap_cnt;
    creq.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
    creq.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &creq) < 0) { perror("REQBUFS CAPTURE"); return 1; }
    printf("REQBUFS CAPTURE: granted=%u (min=%d)\n", creq.count, ctrl.value);
    if (creq.count > 32) { fprintf(stderr, "Too many capture buffers: %u\n", creq.count); return 1; }

    void *cap_map[32] = {0};
    for (uint32_t i = 0; i < creq.count; i++) {
        struct v4l2_buffer b;
        struct v4l2_plane pl[2];
        memset(&b, 0, sizeof(b));
        memset(pl, 0, sizeof(pl));
        b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
        b.memory = V4L2_MEMORY_MMAP;
        b.index = i;
        b.m.planes = pl;
        b.length = cfmt.fmt.pix_mp.num_planes;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) { perror("QUERYBUF CAPTURE"); return 1; }
        cap_map[i] = mmap(NULL, pl[0].length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, pl[0].m.mem_offset);
        if (cap_map[i] == MAP_FAILED) { perror("mmap CAPTURE"); return 1; }
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) { perror("QBUF CAPTURE"); return 1; }
    }

    enum v4l2_buf_type ctype = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
    if (ioctl(fd, VIDIOC_STREAMON, &ctype) < 0) {
        fprintf(stderr, "FAIL: STREAMON CAPTURE failed errno=%d (%s)\n", errno, strerror(errno));
        return 4;
    }
    printf("STREAMON CAPTURE (%s): OK\n", got_fc);

    int decoded = 0;
    int eos_sent = 0;
    int got_eos = 0;
    for (int iter = 0; iter < 120 && !got_eos; iter++) {
        if (next_au >= n_chunks && !eos_sent) {
            struct v4l2_decoder_cmd cmd;
            memset(&cmd, 0, sizeof(cmd));
            cmd.cmd = V4L2_DEC_CMD_STOP;
            ioctl(fd, VIDIOC_DECODER_CMD, &cmd);
            eos_sent = 1;
        }
        struct pollfd pfd = { .fd = fd, .events = POLLIN | POLLOUT | POLLPRI | POLLERR };
        int pr = poll(&pfd, 1, 200);
        if (pr <= 0) continue;
        if (pfd.revents & POLLERR) {
            fprintf(stderr, "POLLERR received during decode!\n");
            break;
        }
        if (pfd.revents & POLLPRI) {
            struct v4l2_event ev;
            memset(&ev, 0, sizeof(ev));
            if (ioctl(fd, VIDIOC_DQEVENT, &ev) == 0 && ev.type == V4L2_EVENT_EOS) {
                printf("EVENT: V4L2_EVENT_EOS\n");
                got_eos = 1;
            }
        }
        if (pfd.revents & POLLOUT) {
            struct v4l2_buffer b;
            struct v4l2_plane pl[1];
            memset(&b, 0, sizeof(b));
            memset(pl, 0, sizeof(pl));
            b.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
            b.memory = V4L2_MEMORY_MMAP;
            b.m.planes = pl;
            b.length = 1;
            if (ioctl(fd, VIDIOC_DQBUF, &b) == 0 && next_au < n_chunks) {
                memcpy(out_map[b.index], chunks[next_au].ptr, chunks[next_au].len);
                pl[0].bytesused = (uint32_t)chunks[next_au].len;
                ioctl(fd, VIDIOC_QBUF, &b);
                next_au++;
            }
        }
        if (pfd.revents & POLLIN) {
            struct v4l2_buffer b;
            struct v4l2_plane pl[2];
            memset(&b, 0, sizeof(b));
            memset(pl, 0, sizeof(pl));
            b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
            b.memory = V4L2_MEMORY_MMAP;
            b.m.planes = pl;
            b.length = cfmt.fmt.pix_mp.num_planes;
            if (ioctl(fd, VIDIOC_DQBUF, &b) == 0) {
                if (pl[0].bytesused > 0) {
                    decoded++;
                    if (decoded == 1) {
                        uint8_t *p = (uint8_t *)cap_map[b.index];
                        uint64_t sum = 0;
                        for (size_t k = 0; k < 4096 && k < pl[0].bytesused; k++) sum += p[k];
                        printf("FIRST_FRAME[%d]: bytesused=%u flags=0x%x first4k_sum=%llu\n",
                               decoded, pl[0].bytesused, b.flags, (unsigned long long)sum);
                    }
                }
                if (b.flags & V4L2_BUF_FLAG_LAST) {
                    printf("V4L2_BUF_FLAG_LAST reached at decoded=%d\n", decoded);
                    got_eos = 1;
                } else {
                    ioctl(fd, VIDIOC_QBUF, &b);
                }
            }
        }
    }

    printf("RESULT(%s): decoded_frames=%d eos=%d\n", got_fc, decoded, got_eos);
    close(fd);
    free(filebuf);
    return decoded > 0 ? 0 : 5;
}
