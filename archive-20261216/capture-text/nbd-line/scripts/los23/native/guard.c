#define _GNU_SOURCE
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/mount.h>
#include <linux/fs.h>
#include <linux/loop.h>
#include <poll.h>
#include <sched.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

static long seconds(void)
{
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now))
        return 0;
    return now.tv_sec;
}

static int block_name(const char *name)
{
    if (strncmp(name, "sd", 2) || !islower((unsigned char)name[2]))
        return 0;
    name += 2;
    while (islower((unsigned char)*name))
        ++name;
    while (isdigit((unsigned char)*name))
        ++name;
    return *name == '\0';
}

static int make_block_node(const char *name, const char *path)
{
    char attr[96];
    unsigned int major_no, minor_no;
    if (snprintf(attr, sizeof(attr), "/sys/class/block/%s/dev", name) >= (int)sizeof(attr))
        return -1;
    FILE *input = fopen(attr, "r");
    if (!input)
        return -1;
    int parsed = fscanf(input, "%u:%u", &major_no, &minor_no);
    fclose(input);
    if (parsed != 2)
        return -1;
    return mknod(path, S_IFBLK | 0600, makedev(major_no, minor_no));
}

static int lock_ufs(void)
{
    static const char node[] = "/dev/tb371fc-ufs-guard";
    DIR *blocks = opendir("/sys/class/block");
    if (!blocks)
        return -1;
    unsigned int disks = 0, count = 0;
    int rc = -1;
    struct dirent *entry;
    while ((entry = readdir(blocks)) != NULL) {
        if (!block_name(entry->d_name))
            continue;
        if (make_block_node(entry->d_name, node))
            goto done;
        int fd = open(node, O_RDONLY | O_CLOEXEC);
        unlink(node);
        if (fd < 0)
            goto done;
        int read_only = 1;
        int status = ioctl(fd, BLKROSET, &read_only);
        read_only = 0;
        if (!status)
            status = ioctl(fd, BLKROGET, &read_only);
        close(fd);
        if (status || !read_only)
            goto done;
        ++count;
        if (strlen(entry->d_name) == 3 && entry->d_name[2] >= 'a' && entry->d_name[2] <= 'f')
            disks |= 1U << (entry->d_name[2] - 'a');
    }
    if (disks == 0x3f) {
        printf("TB371FC_ANDROID_STORAGE_RO disks=6 block_nodes=%u\n", count);
        rc = 0;
    }
done:
    closedir(blocks);
    return rc;
}

static bool send_line(int tty, const char *line, size_t length)
{
    long deadline = seconds() + 2;
    while (length && seconds() < deadline) {
        ssize_t n = write(tty, line, length);
        if (n > 0) {
            line += n;
            length -= (size_t)n;
        } else if (errno == EAGAIN || errno == EINTR) {
            struct pollfd fd = {.fd = tty, .events = POLLOUT};
            poll(&fd, 1, 100);
        } else {
            break;
        }
    }
    return length == 0;
}

static void request_sysrq(int tty, int sysrq, char key, unsigned int sequence)
{
    char marker[96];
    const char label = key == 'w' ? 'W' : 'L';
    int length = snprintf(marker, sizeof(marker),
                          "TB371FC_SYSRQ_%c_REQUEST sequence=%u\n", label, sequence);
    send_line(tty, marker, (size_t)length);
    pid_t child = fork();
    if (child < 0) {
        length = snprintf(marker, sizeof(marker),
                          "TB371FC_SYSRQ_%c_FAILED sequence=%u stage=fork errno=%d\n",
                          label, sequence, errno);
        send_line(tty, marker, (size_t)length);
    }
    if (child != 0)
        return;

    ssize_t written;
    do {
        written = write(sysrq, &key, 1);
    } while (written < 0 && errno == EINTR);
    int error = written < 0 ? errno : EIO;
    bool ok = written == 1;
    if (ok) {
        length = snprintf(marker, sizeof(marker),
                          "TB371FC_SYSRQ_%c_WRITE_COMPLETE sequence=%u\n", label, sequence);
    } else {
        length = snprintf(marker, sizeof(marker),
                          "TB371FC_SYSRQ_%c_FAILED sequence=%u stage=write errno=%d\n",
                          label, sequence, error);
    }
    send_line(tty, marker, (size_t)length);
    _exit(ok ? 0 : 1);
}

static int relay(bool full_kmsg, bool blocked_tasks, bool backtrace)
{
    int log = open("/dev/kmsg", O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    int tty = open("/dev/ttyGS0", O_WRONLY | O_NOCTTY | O_NONBLOCK | O_CLOEXEC);
    int reboot_fd = open("/bin/tb371fc-reboot", O_RDONLY | O_CLOEXEC);
    if (log < 0 || tty < 0 || reboot_fd < 0 || lseek(log, 0, SEEK_END) < 0)
        return -1;
    int sysrq = -1;
    if (blocked_tasks) {
        /* Open before Android init can replace the original root. */
        sysrq = open("/proc/sysrq-trigger", O_WRONLY | O_CLOEXEC);
        if (sysrq < 0) {
            char marker[96];
            int length = snprintf(marker, sizeof(marker),
                                  "TB371FC_SYSRQ_W_FAILED stage=open errno=%d\n", errno);
            send_line(tty, marker, (size_t)length);
        }
    }
    int ready = open("/dev/tb371fc-relay-ready", O_CREAT | O_WRONLY | O_CLOEXEC, 0600);
    if (ready < 0)
        return -1;
    close(ready);
    if (sysrq >= 0)
        signal(SIGCHLD, SIG_IGN);
    long started = seconds();
    long deadline = started + 1150;
    static const int snapshot_delays[] = {10, 20, 30};
    size_t next_snapshot = 0;
    if (sysrq >= 0) {
        char scheduled[80];
        int length = snprintf(scheduled, sizeof(scheduled),
                              "TB371FC_SYSRQ_W_SCHEDULED delays=%d,%d,%d\n",
                              snapshot_delays[0], snapshot_delays[1], snapshot_delays[2]);
        send_line(tty, scheduled, (size_t)length);
    }
    if (sysrq >= 0 && backtrace)
        request_sysrq(tty, sysrq, 'l', 0);
    long next_heartbeat = 0;
    unsigned long ring_overruns = 0;
    unsigned long incomplete_writes = 0;
    struct pollfd fd = {.fd = log, .events = POLLIN};
    long now;
    while ((now = seconds()) < deadline) {
        if (sysrq >= 0 && next_snapshot < sizeof(snapshot_delays) / sizeof(snapshot_delays[0]) &&
            now >= started + snapshot_delays[next_snapshot]) {
            ++next_snapshot;
            request_sysrq(tty, sysrq, 'w', (unsigned int)next_snapshot);
        }
        if (full_kmsg && now >= next_heartbeat) {
            char heartbeat[160];
            int length = snprintf(heartbeat, sizeof(heartbeat),
                "TB371FC_KMSG_HEARTBEAT uptime=%ld ring_overruns=%lu incomplete_writes=%lu\n",
                now, ring_overruns, incomplete_writes);
            incomplete_writes += !send_line(tty, heartbeat, (size_t)length);
            next_heartbeat = now + 1;
        }
        if (poll(&fd, 1, 200) <= 0)
            continue;
        char frame[8192 + sizeof("TB371FC_KMSG ") - 1] = "TB371FC_KMSG ";
        char *record = frame + sizeof("TB371FC_KMSG ") - 1;
        ssize_t n = read(log, record, sizeof(frame) - (size_t)(record - frame) - 1);
        if (n < 0 && errno == EPIPE)
            ++ring_overruns;
        if (n < 0 && (errno == EACCES || errno == EPERM)) {
            /* The kernel console remains available after Android takes over. */
            if (full_kmsg) {
                const char disabled[] = "TB371FC_KMSG_READER_DISABLED permission denied\n";
                incomplete_writes += !send_line(tty, disabled, sizeof(disabled) - 1);
            }
            close(log);
            fd.fd = -1;
        }
        if (n <= 0)
            continue;
        record[n] = '\0';
        char *message = strchr(record, ';');
        if (!message)
            continue;
        ++message;
        if (full_kmsg)
            incomplete_writes += !send_line(tty, frame, (size_t)(record - frame) + (size_t)n);
        else if (strstr(message, "TB371FC-LINUX618-DIAG:") || strstr(message, "init:") || strstr(message, "fs_mgr") ||
            strstr(message, "EXT4-fs (loop0)") || strstr(message, "TB371FC_ANDROID_") ||
            strstr(message, "TB371FC_NATIVE_"))
            send_line(tty, message, strlen(message));
        if (strstr(message, "TB371FC_NATIVE_SYS_BOOT_COMPLETED") ||
            strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_FAIL") ||
            strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_PREPARE_FAIL") ||
            strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_HANDOFF_FAIL")) {
            long early = seconds() + 8;
            if (early < deadline)
                deadline = early;
        }
    }
    static const char ending[] = "TB371FC_ANDROID_REBOOT_BOOTLOADER\n";
    send_line(tty, ending, sizeof(ending) - 1);
    char *const args[] = {"tb371fc-reboot", NULL};
    fexecve(reboot_fd, args, environ);
    return -1;
}

static int handoff(void)
{
    /* Keep the relay and watchdog in the original mount namespace. */
    if (unshare(CLONE_NEWNS) ||
        mount(NULL, "/", NULL, MS_REC | MS_PRIVATE, NULL) ||
        umount2("/sys", MNT_DETACH) ||
        umount2("/proc", MNT_DETACH))
        return -1;
    /* This descriptor survives Android init's /dev replacement and switch_root. */
    int tty = open("/dev/ttyGS0", O_WRONLY | O_NOCTTY | O_NONBLOCK);
    if (tty < 0)
        return -1;
    if (tty != 9) {
        int result = dup2(tty, 9);
        close(tty);
        if (result < 0)
            return -1;
    }
    execl("/android-init", "init", (char *)NULL);
    return -1;
}

int main(int argc, char *argv[])
{
    if (argc == 2 && !strcmp(argv[1], "prepare")) {
        if (lock_ufs()) {
            perror("TB371FC_ANDROID_PREPARE_FAIL");
            return 1;
        }
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "handoff")) {
        handoff();
        perror("TB371FC_ANDROID_FIRSTSTAGE_HANDOFF_FAIL");
    }
    if (argc == 2 && (!strcmp(argv[1], "relay") || !strcmp(argv[1], "relay-kmsg") ||
                      !strcmp(argv[1], "relay-kmsg-w") || !strcmp(argv[1], "relay-kmsg-w-backtrace"))) {
        bool backtrace = !strcmp(argv[1], "relay-kmsg-w-backtrace");
        relay(strcmp(argv[1], "relay") != 0, backtrace || !strcmp(argv[1], "relay-kmsg-w"),
              backtrace);
        perror("TB371FC_ANDROID_RELAY_FAIL");
    }
    return 1;
}
