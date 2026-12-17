#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct AMediaCodec AMediaCodec;
typedef struct AMediaFormat AMediaFormat;
typedef struct AMediaCodecBufferInfo {
    int32_t offset;
    int32_t size;
    int64_t presentationTimeUs;
    uint32_t flags;
} AMediaCodecBufferInfo;

enum {
    AMEDIACODEC_BUFFER_FLAG_END_OF_STREAM = 4,
    AMEDIACODEC_INFO_TRY_AGAIN_LATER = -1,
    AMEDIACODEC_INFO_OUTPUT_FORMAT_CHANGED = -2,
    AMEDIACODEC_INFO_OUTPUT_BUFFERS_CHANGED = -3,
};

typedef AMediaCodec* (*fn_createByName)(const char*);
typedef int (*fn_delete)(AMediaCodec*);
typedef int (*fn_configure)(AMediaCodec*, const AMediaFormat*, void*, void*, uint32_t);
typedef int (*fn_start)(AMediaCodec*);
typedef int (*fn_stop)(AMediaCodec*);
typedef int (*fn_flush)(AMediaCodec*);
typedef ssize_t (*fn_deqIn)(AMediaCodec*, int64_t);
typedef uint8_t* (*fn_getInBuf)(AMediaCodec*, size_t, size_t*);
typedef int (*fn_qIn)(AMediaCodec*, size_t, off_t, size_t, uint64_t, uint32_t);
typedef ssize_t (*fn_deqOut)(AMediaCodec*, AMediaCodecBufferInfo*, int64_t);
typedef uint8_t* (*fn_getOutBuf)(AMediaCodec*, size_t, size_t*);
typedef int (*fn_relOut)(AMediaCodec*, size_t, int);
typedef AMediaFormat* (*fn_getOutFmt)(AMediaCodec*);
typedef AMediaFormat* (*fn_fmtNew)(void);
typedef int (*fn_fmtDel)(AMediaFormat*);
typedef void (*fn_fmtSetStr)(AMediaFormat*, const char*, const char*);
typedef void (*fn_fmtSetInt)(AMediaFormat*, const char*, int32_t);
typedef const char* (*fn_fmtToStr)(AMediaFormat*);

typedef struct { const uint8_t *ptr; size_t len; } Chunk;

static int find_sc(const uint8_t *buf, size_t len, size_t from, size_t *sc_len) {
    for (size_t i = from; i + 3 < len; i++) {
        if (buf[i]==0 && buf[i+1]==0 && buf[i+2]==1) { *sc_len=3; return (int)i; }
        if (i+4<len && buf[i]==0 && buf[i+1]==0 && buf[i+2]==0 && buf[i+3]==1) { *sc_len=4; return (int)i; }
    }
    return -1;
}

static int split_aus(const uint8_t *buf, size_t len, Chunk *out, int max_c) {
    int n = 0; size_t sc_len = 0;
    int first = find_sc(buf, len, 0, &sc_len);
    if (first < 0) return 0;
    size_t au_start = (size_t)first, pos = (size_t)first + sc_len;
    int has_vcl = 0;
    while (pos < len) {
        size_t nsc = 0;
        int nxt = find_sc(buf, len, pos, &nsc);
        uint8_t nt = (buf[pos] >> 1) & 0x3f;
        if (nt <= 31) {
            int fs = (pos + 2 < len) ? ((buf[pos + 2] & 0x80) != 0) : 1;
            if (has_vcl && fs && n < max_c) {
                size_t cur = pos - sc_len;
                out[n].ptr = buf + au_start; out[n].len = cur - au_start; n++;
                au_start = cur;
            }
            has_vcl = 1;
        } else if (has_vcl && (nt==32 || nt==33 || nt==34 || nt==35)) {
            size_t cur = pos - sc_len;
            if (n < max_c) { out[n].ptr = buf + au_start; out[n].len = cur - au_start; n++; }
            au_start = cur; has_vcl = 0;
        }
        if (nxt < 0) break;
        sc_len = nsc; pos = (size_t)nxt + nsc;
    }
    if (au_start < len && n < max_c) { out[n].ptr = buf + au_start; out[n].len = len - au_start; n++; }
    return n;
}

static uint8_t* load_file(const char *p, size_t *sz) {
    FILE *f = fopen(p, "rb");
    if (!f) { perror(p); exit(1); }
    fseek(f, 0, SEEK_END); *sz = (size_t)ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *b = malloc(*sz);
    if (!b || fread(b, 1, *sz, f) != *sz) { perror("fread"); exit(1); }
    fclose(f);
    return b;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s <file1.h265> <w1> <h1> [file2_drc.h265]\n", argv[0]);
        return 2;
    }
    void *blib = dlopen("libbinder_ndk.so", RTLD_NOW);
    if (blib) {
        void (*startPool)(void) = dlsym(blib, "ABinderProcess_startThreadPool");
        if (startPool) startPool();
    }
    void *lib = dlopen("libmediandk.so", RTLD_NOW);
    if (!lib) { fprintf(stderr, "dlopen: %s\n", dlerror()); return 1; }
    fn_createByName createByName = dlsym(lib, "AMediaCodec_createCodecByName");
    fn_delete delCodec = dlsym(lib, "AMediaCodec_delete");
    fn_configure configure = dlsym(lib, "AMediaCodec_configure");
    fn_start start = dlsym(lib, "AMediaCodec_start");
    fn_stop stop = dlsym(lib, "AMediaCodec_stop");
    fn_flush flush = dlsym(lib, "AMediaCodec_flush");
    fn_deqIn deqIn = dlsym(lib, "AMediaCodec_dequeueInputBuffer");
    fn_getInBuf getInBuf = dlsym(lib, "AMediaCodec_getInputBuffer");
    fn_qIn qIn = dlsym(lib, "AMediaCodec_queueInputBuffer");
    fn_deqOut deqOut = dlsym(lib, "AMediaCodec_dequeueOutputBuffer");
    fn_getOutBuf getOutBuf = dlsym(lib, "AMediaCodec_getOutputBuffer");
    fn_relOut relOut = dlsym(lib, "AMediaCodec_releaseOutputBuffer");
    fn_getOutFmt getOutFmt = dlsym(lib, "AMediaCodec_getOutputFormat");
    fn_fmtNew fmtNew = dlsym(lib, "AMediaFormat_new");
    fn_fmtDel fmtDel = dlsym(lib, "AMediaFormat_delete");
    fn_fmtSetStr fmtSetStr = dlsym(lib, "AMediaFormat_setString");
    fn_fmtSetInt fmtSetInt = dlsym(lib, "AMediaFormat_setInt32");
    fn_fmtToStr fmtToStr = dlsym(lib, "AMediaFormat_toString");

    AMediaCodec *c = createByName("c2.v4l2.hevc.decoder");
    if (!c) { fprintf(stderr, "FAIL: createCodecByName(c2.v4l2.hevc.decoder)\n"); return 1; }
    AMediaFormat *fmt = fmtNew();
    fmtSetStr(fmt, "mime", "video/hevc");
    fmtSetInt(fmt, "width", atoi(argv[2]));
    fmtSetInt(fmt, "height", atoi(argv[3]));
    if (argc >= 5 && strncmp(argv[4], "cf=", 3) == 0) {
        fmtSetInt(fmt, "color-format", atoi(argv[4] + 3));
    }
    int rc = configure(c, fmt, NULL, NULL, 0);
    printf("configure(%sx%s) rc=%d\n", argv[2], argv[3], rc);
    if (rc != 0) return 3;
    rc = start(c);
    printf("start rc=%d\n", rc);
    if (rc != 0) return 4;

    int phases = (argc >= 5 && strncmp(argv[4], "cf=", 3) != 0) ? 2 : 1;
    int total_out = 0;
    for (int ph = 0; ph < phases; ph++) {
        const char *fpath = (ph == 0) ? argv[1] : argv[4];
        if (ph == 1) {
            rc = flush(c);
            printf("DRC flush rc=%d\n", rc);
            if (rc != 0) return 5;
        }
        size_t fsz = 0;
        uint8_t *fb = load_file(fpath, &fsz);
        Chunk aus[128];
        int naus = split_aus(fb, fsz, aus, 128);
        printf("Phase %d: %s (%zu B, %d AUs)\n", ph+1, fpath, fsz, naus);

        int sent = 0, eos_sent = 0, got_eos = 0, ph_out = 0;
        for (int iter = 0; iter < 300 && !got_eos; iter++) {
            if (!eos_sent) {
                ssize_t idx = deqIn(c, 10000);
                if (idx >= 0) {
                    size_t bsz = 0;
                    uint8_t *ib = getInBuf(c, (size_t)idx, &bsz);
                    if (sent < naus) {
                        size_t cp = aus[sent].len < bsz ? aus[sent].len : bsz;
                        memcpy(ib, aus[sent].ptr, cp);
                        rc = qIn(c, (size_t)idx, 0, cp, (uint64_t)(ph*1000000 + sent*33333), 0);
                        if (rc != 0) { fprintf(stderr, "qIn fail rc=%d\n", rc); return 6; }
                        sent++;
                    } else {
                        rc = qIn(c, (size_t)idx, 0, 0, 0, AMEDIACODEC_BUFFER_FLAG_END_OF_STREAM);
                        if (rc != 0) { fprintf(stderr, "qIn EOS fail rc=%d\n", rc); return 6; }
                        eos_sent = 1;
                    }
                } else if (idx < -10) {
                    fprintf(stderr, "deqIn error: %zd\n", idx);
                    return 7;
                }
            }
            AMediaCodecBufferInfo info;
            ssize_t oidx = deqOut(c, &info, 20000);
            if (oidx == AMEDIACODEC_INFO_OUTPUT_FORMAT_CHANGED) {
                AMediaFormat *of = getOutFmt(c);
                printf("Phase %d OUTPUT_FORMAT_CHANGED: %s\n", ph+1, fmtToStr(of));
                fmtDel(of);
            } else if (oidx >= 0) {
                if (info.size > 0) {
                    ph_out++; total_out++;
                    if (ph_out == 1) {
                        size_t osz = 0;
                        uint8_t *ob = getOutBuf(c, (size_t)oidx, &osz);
                        uint64_t sum = 0;
                        if (ob) { for (int k=0; k<4096 && k<info.size; k++) sum += ob[k]; }
                        printf("Phase %d FIRST_OUT: size=%d first4k_sum=%llu\n", ph+1, info.size, (unsigned long long)sum);
                    }
                }
                relOut(c, (size_t)oidx, 0);
                if (info.flags & AMEDIACODEC_BUFFER_FLAG_END_OF_STREAM) {
                    got_eos = 1;
                }
            } else if (oidx < -10) {
                fprintf(stderr, "FAIL: deqOut error: %zd\n", oidx);
                return 8;
            }
        }
        printf("Phase %d RESULT: out_frames=%d eos=%d\n", ph+1, ph_out, got_eos);
        free(fb);
        if (ph_out <= 0) return 9;
    }

    stop(c);
    delCodec(c);
    fmtDel(fmt);
    printf("ALL_PASS total_out=%d\n", total_out);
    return 0;
}
