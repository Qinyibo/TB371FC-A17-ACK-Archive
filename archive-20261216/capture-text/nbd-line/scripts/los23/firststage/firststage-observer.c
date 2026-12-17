#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>

static void probe_policy(int log)
{
    const char *input = "/tb371fc-los23-vendor-b.policy";
    struct stat info;
    int selected = open(input, O_RDONLY | O_CLOEXEC);
    if (selected < 0 || fstat(selected, &info) || info.st_size <= 0 ||
        info.st_size > 8 * 1024 * 1024) {
        dprintf(log, "TB371FC_ANDROID_POLICY_FAIL operation=fixture errno=%d\n", errno);
        return;
    }
    FILE *policy = fdopen(selected, "rb");
    if (!policy) {
        close(selected);
        dprintf(log, "TB371FC_ANDROID_POLICY_FAIL operation=fdopen errno=%d\n", errno);
        return;
    }
    size_t bytes = (size_t)info.st_size;
    void *data = malloc(bytes);
    if (!data || fread(data, 1, bytes, policy) != bytes) {
        fclose(policy);
        free(data);
        dprintf(log, "TB371FC_ANDROID_POLICY_FAIL operation=read errno=%d\n", errno);
        return;
    }
    fclose(policy);

    int target = open("/sys/fs/selinux/load", O_WRONLY | O_CLOEXEC);
    if (target < 0) {
        dprintf(log, "TB371FC_ANDROID_POLICY_FAIL operation=open_load errno=%d\n", errno);
        free(data);
        return;
    }
    dprintf(log, "TB371FC_ANDROID_POLICY_TRY bytes=%zu\n", bytes);
    ssize_t written = write(target, data, bytes);
    int error = errno;
    close(target);
    free(data);
    if (written != (ssize_t)bytes) {
        dprintf(log, "TB371FC_ANDROID_POLICY_FAIL operation=write_load result=%zd errno=%d\n",
                written, error);
        return;
    }

    int enforcing = -1;
    FILE *mode = fopen("/sys/fs/selinux/enforce", "r");
    if (mode) {
        if (fscanf(mode, "%d", &enforcing) != 1)
            enforcing = -1;
        fclose(mode);
    }
    dprintf(log, "TB371FC_ANDROID_POLICY_PASS source=los23-vendor-b bytes=%zu enforcing=%d\n",
            bytes, enforcing);
}

int main(int argc, char *argv[])
{
    const int log = 9;
    static const char entry[] = "TB371FC_ANDROID_OBSERVER_ENTER\n";
    if (write(log, entry, sizeof(entry) - 1) < 0)
        perror("TB371FC_ANDROID_OBSERVER_CDC");
    struct statvfs fs;
    char marker[64] = "";
    FILE *file = fopen("/tb371fc-system-fixture", "r");
    if (file) {
        if (!fgets(marker, sizeof(marker), file))
            marker[0] = '\0';
        fclose(file);
    }
    int valid = getpid() == 1 && argc == 2 && !strcmp(argv[1], "selinux_setup") &&
        !statvfs("/", &fs) && (fs.f_flag & ST_RDONLY) &&
        !strcmp(marker, "TB371FC-ANDROID16-FIRST-STAGE-FIXTURE\n");
    if (valid)
        dprintf(log, "TB371FC_ANDROID_FIRSTSTAGE_PASS pid=1 root=ext4 ro next=selinux_setup observer=fixture\n");
    else
        dprintf(log, "TB371FC_ANDROID_FIRSTSTAGE_FAIL pid=%d argc=%d observer=fixture\n", getpid(), argc);
    FILE *mounts = fopen("/proc/mounts", "r");
    if (mounts) {
        char line[512];
        while (fgets(line, sizeof(line), mounts)) {
            if (strstr(line, " / ext4 "))
                dprintf(log, "TB371FC_ANDROID_ROOT_MOUNT %s", line);
        }
        fclose(mounts);
    }
    if (valid)
        probe_policy(log);
    close(log);
    for (;;)
        pause();
}
