#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
#include <linux/fs.h>
#include <sys/ioctl.h>
#include <stdlib.h>
#include <pthread.h>
#include <time.h>
#include <stdatomic.h>
#include <stdint.h>
static int fd;
static atomic_uint next;
static pthread_barrier_t ready;
enum { BS=1048576,N=1536 };
static double tick(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec*1e-9;}
static void *run(void *ptr){
 void *buf=0;if(posix_memalign(&buf,65536,BS))abort();
 pthread_barrier_wait(&ready);
 for(;;){
 unsigned i=atomic_fetch_add(&next,1);if(i>=N)break;
 if(pread(fd,buf,BS,(off_t)i*BS)!=BS){perror("pread");exit(4);}
 }
 free(buf);return NULL;
}
int main(int argc,char **argv){
 int n=argc==2?atoi(argv[1]):0;
 if(n!=1 && n!=4)return 2;
 fd=open("/dev/block/mapper/system_a",O_RDONLY|O_DIRECT|O_CLOEXEC);
 if(fd<0){perror("open");return 3;}
 int ro=0;uint64_t size=0;
 if(ioctl(fd,BLKROGET,&ro)||ro!=1||ioctl(fd,BLKGETSIZE64,&size)||size<(uint64_t)N*BS)return 5;
 pthread_t threads[4];
 if(pthread_barrier_init(&ready,NULL,n+1))return 6;
 for(int j=0;j<n;j++)if(pthread_create(&threads[j],NULL,run,NULL))return 7;
 double t=tick();pthread_barrier_wait(&ready);
 for(int j=0;j<n;j++)if(pthread_join(threads[j],NULL))return 8;
 double d=tick()-t;
 printf("%d readers, %d MiB %.3f s %.1f MiB/s %.1f MB/s\n",n,N,d,N/d,N*BS/1e6/d);
 close(fd);return 0;
}
