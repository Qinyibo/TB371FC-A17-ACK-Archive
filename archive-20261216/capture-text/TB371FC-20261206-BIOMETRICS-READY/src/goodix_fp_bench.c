#include <errno.h>
#include <fcntl.h>
#include <linux/netlink.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#define GF_IOC_MAGIC 'g'
#define GF_IOC_INIT _IOR(GF_IOC_MAGIC, 0, uint8_t)
#define GF_IOC_EXIT _IO(GF_IOC_MAGIC, 1)
#define GF_IOC_RESET _IO(GF_IOC_MAGIC, 2)
#define GF_IOC_ENABLE_IRQ _IO(GF_IOC_MAGIC, 3)
#define GF_IOC_DISABLE_IRQ _IO(GF_IOC_MAGIC, 4)
#define GF_IOC_ENABLE_POWER _IO(GF_IOC_MAGIC, 7)
#define GF_IOC_DISABLE_POWER _IO(GF_IOC_MAGIC, 8)
#define NETLINK_TEST 25
#define GF_NET_EVENT_IRQ 1

static volatile sig_atomic_t g_stop = 0;
static void on_sig(int s) { (void)s; g_stop = 1; }

int main(int argc, char **argv) {
    int wait_sec = (argc > 1) ? atoi(argv[1]) : 8;
    int do_reset = (argc > 2) ? atoi(argv[2]) : 1;
    int fd = -1, nl = -1;
    uint8_t netlink_route = NETLINK_TEST;
    struct sockaddr_nl src_addr, dst_addr;
    char nlbuf[NLMSG_SPACE(100)];
    struct nlmsghdr *nlh;
    int irq_events = 0;

    signal(SIGINT, on_sig);
    signal(SIGTERM, on_sig);

    fd = open("/dev/goodix_fp", O_RDWR);
    if (fd < 0) {
        fprintf(stderr, "open(/dev/goodix_fp) failed: %s (errno=%d)\n", strerror(errno), errno);
        return 2;
    }
    printf("OPEN /dev/goodix_fp OK (fd=%d)\n", fd);

    nl = socket(PF_NETLINK, SOCK_RAW, NETLINK_TEST);
    if (nl >= 0) {
        memset(&src_addr, 0, sizeof(src_addr));
        src_addr.nl_family = AF_NETLINK;
        src_addr.nl_pid = (uint32_t)getpid();
        src_addr.nl_groups = 0;
        if (bind(nl, (struct sockaddr *)&src_addr, sizeof(src_addr)) == 0) {
            memset(nlbuf, 0, sizeof(nlbuf));
            nlh = (struct nlmsghdr *)nlbuf;
            nlh->nlmsg_len = NLMSG_SPACE(16);
            nlh->nlmsg_pid = (uint32_t)getpid();
            memcpy(NLMSG_DATA(nlh), "bench", 6);
            memset(&dst_addr, 0, sizeof(dst_addr));
            dst_addr.nl_family = AF_NETLINK;
            sendto(nl, nlbuf, nlh->nlmsg_len, 0, (struct sockaddr *)&dst_addr, sizeof(dst_addr));
            printf("NETLINK_REGISTER pid=%u OK\n", (unsigned)getpid());
        } else {
            fprintf(stderr, "netlink bind failed: %s\n", strerror(errno));
            close(nl);
            nl = -1;
        }
    } else {
        fprintf(stderr, "netlink socket(%d) failed: %s\n", NETLINK_TEST, strerror(errno));
    }

    if (ioctl(fd, GF_IOC_INIT, &netlink_route) == 0)
        printf("GF_IOC_INIT OK (netlink_route=%u)\n", netlink_route);
    else
        fprintf(stderr, "GF_IOC_INIT failed: %s\n", strerror(errno));

    if (ioctl(fd, GF_IOC_ENABLE_POWER) == 0)
        printf("GF_IOC_ENABLE_POWER OK\n");
    else
        fprintf(stderr, "GF_IOC_ENABLE_POWER failed: %s\n", strerror(errno));

    if (do_reset) {
        if (ioctl(fd, GF_IOC_RESET) == 0)
            printf("GF_IOC_RESET OK\n");
        else
            fprintf(stderr, "GF_IOC_RESET failed: %s\n", strerror(errno));
    }

    if (ioctl(fd, GF_IOC_ENABLE_IRQ) == 0)
        printf("GF_IOC_ENABLE_IRQ OK\n");
    else
        fprintf(stderr, "GF_IOC_ENABLE_IRQ failed: %s\n", strerror(errno));

    if (nl >= 0 && wait_sec > 0) {
        printf("LISTENING for finger touch IRQ events for %d seconds...\n", wait_sec);
        fflush(stdout);
        for (int s = 0; s < wait_sec && !g_stop; s++) {
            struct pollfd pfd = { .fd = nl, .events = POLLIN };
            int rc = poll(&pfd, 1, 1000);
            if (rc > 0 && (pfd.revents & POLLIN)) {
                ssize_t n = recv(nl, nlbuf, sizeof(nlbuf), 0);
                if (n >= (ssize_t)NLMSG_HDRLEN) {
                    struct nlmsghdr *rh = (struct nlmsghdr *)nlbuf;
                    char cmd = *(char *)NLMSG_DATA(rh);
                    irq_events++;
                    printf("NETLINK_EVENT #%d type=%d (GF_NET_EVENT_IRQ=%d)\n",
                           irq_events, (int)cmd, GF_NET_EVENT_IRQ);
                    fflush(stdout);
                }
            }
        }
    }

    ioctl(fd, GF_IOC_DISABLE_IRQ);
    ioctl(fd, GF_IOC_EXIT);
    if (nl >= 0) close(nl);
    close(fd);
    printf("BENCH_DONE irq_events=%d\n", irq_events);
    return 0;
}
