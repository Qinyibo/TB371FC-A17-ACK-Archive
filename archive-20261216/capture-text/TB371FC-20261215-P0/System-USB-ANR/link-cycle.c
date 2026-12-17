// One-shot host diagnostic. No writes to power state or storage.
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/timerfd.h>
#include <time.h>
#include <unistd.h>

static int set_link(const char *s) {
    int fd = open("/sys/class/udc/a600000.usb/soft_connect", O_WRONLY|O_CLOEXEC);
    if (fd < 0) { perror("open soft_connect"); return -1; }
    ssize_t n = write(fd,s,strlen(s));
    if (n != (ssize_t)strlen(s)) { perror(s); close(fd); return -1; }
    return close(fd);
}
static double seconds(clockid_t clock) {
    struct timespec t;
    if (clock_gettime(clock,&t)) { perror("clock"); return -1; }
    return t.tv_sec + t.tv_nsec * 1e-9;
}
int main(int argc,char **argv){
    if(argc!=2 || (strcmp(argv[1],"timer") && strcmp(argv[1],"cycle")))return 2;
    int run = !strcmp(argv[1],"cycle");
    signal(SIGHUP,SIG_IGN);
    signal(SIGPIPE,SIG_IGN);
    int fd=timerfd_create(CLOCK_BOOTTIME_ALARM,TFD_CLOEXEC);
    if(fd<0){perror("timerfd_create");return 3;}
    struct itimerspec alarm={.it_value={.tv_sec=run?8:1}};
    if(timerfd_settime(fd,0,&alarm,NULL)){perror("settime");return 4;}
    double b=seconds(CLOCK_BOOTTIME),m=seconds(CLOCK_MONOTONIC);
    if (run && set_link("disconnect")) return 5;
    uint64_t count=0;
    ssize_t result;
    do { result=read(fd,&count,sizeof(count)); }while(result<0 && errno==EINTR);
    int err=errno;
    if (run && set_link("connect"))return 6;
    if (result!=sizeof(count) || count!=1){errno=err;perror("alarm read");return 7;}
    printf("alarm OK start %.3f elapsed %.3f awake %.3f\n",b,seconds(CLOCK_BOOTTIME)-b,seconds(CLOCK_MONOTONIC)-m);
    return 0;
}
