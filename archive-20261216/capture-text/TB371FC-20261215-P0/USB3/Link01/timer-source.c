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
    struct itimerspec alarm={.it_value={.tv_sec=run?12:1}};
    if(timerfd_settime(fd,0,&alarm,NULL)){perror("settime");return 4;}
    double b=seconds(CLOCK_BOOTTIME),m=seconds(CLOCK_MONOTONIC);
    if (run) { puts("alarm armed"); fflush(stdout); }
    uint64_t count=0;
    ssize_t result;
    do { result=read(fd,&count,sizeof(count)); }while(result<0 && errno==EINTR);
    int err=errno;
    if (result!=sizeof(count) || count!=1){errno=err;perror("alarm read");return 7;}
    printf("alarm OK start %.3f elapsed %.3f awake %.3f\n",b,seconds(CLOCK_BOOTTIME)-b,seconds(CLOCK_MONOTONIC)-m);
    return 0;
}
