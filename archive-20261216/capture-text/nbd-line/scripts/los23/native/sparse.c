#define _FILE_OFFSET_BITS 64
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    uint64_t data[512];
    off_t total = 0;
    if (argc != 2)
        return 2;
    FILE *out = fopen(argv[1], "wb");
    if (!out)
        return 1;
    size_t length;
    while ((length = fread(data, 1, sizeof(data), stdin)) != 0) {
        int all_zero = length == sizeof(data);
        if (all_zero) {
            for (size_t i = 0; i < sizeof(data) / sizeof(data[0]); i++) {
                if (data[i] != 0) {
                    all_zero = 0;
                    break;
                }
            }
        }
        if (all_zero ? fseeko(out, length, SEEK_CUR) : fwrite(data, 1, length, out) != length)
            return 1;
        total += length;
    }
    if (ferror(stdin) || fflush(out) || ftruncate(fileno(out), total))
        return 1;
    return fclose(out) != 0;
}
