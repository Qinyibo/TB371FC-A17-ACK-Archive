#define _GNU_SOURCE
#include <sched.h>
#include <stdio.h>
#include <sys/mount.h>
#include <unistd.h>
int main(void) {
 if (unshare(CLONE_NEWNS) < 0) { perror("unshare"); return 1; }
 if (mount(0,"/",0,MS_REC|MS_PRIVATE,0) < 0) { perror("private"); return 2; }
 if (mount("/data/local/tmp/tb371fc-libEGL-yuv.so","/vendor/lib64/egl/libEGL_mesa.so",0,MS_BIND,0)<0) { perror("bind");return 3; }
 execl("/data/local/tmp/tb371fc-yuv-import","tb371fc-yuv-import",(char*)0);
 perror("exec");return 4;
}
