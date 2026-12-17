/* Record image xattrs during fsck extraction on a build host without CAP_SYS_ADMIN. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>

int lsetxattr(const char *path, const char *name, const void *value,
              size_t size, int flags)
{
    const char *output = getenv("TB371FC_EROFS_XATTRS");
    const unsigned char *bytes = value;
    FILE *stream;

    (void)flags;
    if (!output || !*output || strpbrk(path, "\r\n\t") || strpbrk(name, "\r\n\t")) {
        errno = EINVAL;
        return -1;
    }
    stream = fopen(output, "a");
    if (!stream)
        return -1;
    fprintf(stream, "%s\t%s\t", path, name);
    for (size_t index = 0; index < size; ++index)
        fprintf(stream, "%02x", bytes[index]);
    fputc('\n', stream);
    if (ferror(stream)) {
        fclose(stream);
        errno = EIO;
        return -1;
    }
    return fclose(stream);
}
