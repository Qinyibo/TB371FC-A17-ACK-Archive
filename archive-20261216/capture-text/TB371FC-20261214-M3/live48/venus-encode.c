// SPDX-License-Identifier: Apache-2.0
// On-device V4L2 mem2mem exercise, synthetic NV12 only.
#include <errno.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#define RAW V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE
#define BITSTREAM V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE
enum { N = 36 };
static int fd;
static unsigned width,height;
struct pool { unsigned type,count,bytes,stride,lines; void* ptr[64]; };
static struct pool src={.type=RAW},dst={.type=BITSTREAM};
#define CALL(op,arg) do {if(ioctl(fd,op,arg)<0){perror(#op);exit(2);}}while(0)
static void configure(struct pool *p,unsigned codec) {
 struct v4l2_format fmt={.type=p->type};
 struct v4l2_pix_format_mplane *m=&fmt.fmt.pix_mp;
 m->width=width; m->height=height; m->pixelformat=codec; m->field=V4L2_FIELD_NONE;
 CALL(VIDIOC_S_FMT,&fmt);
 if(m->pixelformat!=codec || m->num_planes!=1) {fprintf(stderr,"format refused\n");exit(3);}
 p->bytes=m->plane_fmt[0].sizeimage;
 p->stride=m->plane_fmt[0].bytesperline;
 p->lines=m->height;
 printf("type=%u format=%.4s %ux%u stride=%u size=%u\n",p->type,(char*)&codec,m->width,m->height,p->stride,p->bytes);
}
static void allocate(struct pool *p) {
 struct v4l2_requestbuffers r={.type=p->type,.count=6,.memory=V4L2_MEMORY_MMAP};
 CALL(VIDIOC_REQBUFS,&r); p->count=r.count;
 printf("type=%u slots=%u\n",p->type,p->count);
 if(!r.count||r.count>64)exit(4);
 for(unsigned i=0;i<r.count;i++){
  struct v4l2_plane pl={0};
  struct v4l2_buffer b={.type=p->type,.index=i,.memory=V4L2_MEMORY_MMAP,.length=1,.m.planes=&pl};
  CALL(VIDIOC_QUERYBUF,&b);
  if(pl.length<p->bytes)exit(5);
  p->ptr[i]=mmap(NULL,pl.length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,pl.m.mem_offset);
  if(p->ptr[i]==MAP_FAILED){perror("mmap");exit(6);}
 }
}
static void queue(struct pool *p,unsigned i,unsigned frame) {
 struct v4l2_plane pl={.length=p->bytes};
 struct v4l2_buffer b={.type=p->type,.index=i,.memory=V4L2_MEMORY_MMAP,.length=1,.m.planes=&pl,.field=V4L2_FIELD_NONE};
 if(p==&src){
  unsigned ysize=p->stride*p->lines;
  uint8_t *buf=p->ptr[i];
  if(width>p->stride||height>p->lines||ysize+ysize/2>p->bytes)exit(7);
  memset(buf,128,p->bytes);
  for(unsigned y=0;y<height;y++)
    for(unsigned x=0;x<width;x++)
      buf[p->stride*y+x]=16+((x/8+y/8+frame*3)%220);
  pl.bytesused=p->bytes;
  b.timestamp.tv_sec=frame/30;
  b.timestamp.tv_usec=(frame%30)*1000000/30;
 }
 CALL(VIDIOC_QBUF,&b);
}
int main(int argc,char **argv) {
 setbuf(stdout,NULL);
 if(argc!=4 || (strcmp(argv[1],"avc")&&strcmp(argv[1],"hevc")))return 1;
 width=atoi(argv[2]);height=atoi(argv[3]);
 if(!((width==640&&height==480)||(width==1920&&height==1080)||(width==3840&&height==2160)))return 1;
 fd=open("/dev/video15",O_RDWR|O_NONBLOCK|O_CLOEXEC);
 if(fd<0){perror("video15");return 1;}
 struct v4l2_capability cap={0};CALL(VIDIOC_QUERYCAP,&cap);
 printf("driver=%s card=%s caps=%x\n",cap.driver,cap.card,cap.device_caps);
 if(!strstr((char*)cap.driver,"venus")||!(cap.device_caps&V4L2_CAP_VIDEO_M2M_MPLANE))return 1;
 configure(&dst,!strcmp(argv[1],"avc")?V4L2_PIX_FMT_H264:V4L2_PIX_FMT_HEVC);
 configure(&src,V4L2_PIX_FMT_NV12);
 struct v4l2_selection sel={.type=V4L2_BUF_TYPE_VIDEO_OUTPUT,.target=V4L2_SEL_TGT_CROP,.r={0,0,width,height}};
 CALL(VIDIOC_S_SELECTION,&sel);
 if(sel.r.width!=width||sel.r.height!=height)return 8;
 struct v4l2_streamparm par={.type=RAW,.parm.output.timeperframe={1,30}};
 CALL(VIDIOC_S_PARM,&par);
 FILE *f=fopen("stream.bin","wbx");if(!f){perror("stream.bin");return 9;}
 allocate(&src); allocate(&dst);
 for(unsigned i=0;i<dst.count;i++)queue(&dst,i,0);
 unsigned sent=0,done=0,packets=0;
 for(;sent<src.count && sent<N;sent++)queue(&src,sent,sent);
 CALL(VIDIOC_STREAMON,&src.type);CALL(VIDIOC_STREAMON,&dst.type);
 int eos=0;
 while(!eos){
  struct pollfd ev={.fd=fd,.events=POLLIN|(done<N?POLLOUT:0)};
  int rc=poll(&ev,1,4000);
  if(rc<=0||(ev.revents&(POLLERR|POLLHUP|POLLNVAL))){fprintf(stderr,"poll %d flags=%x in=%u done=%u packets=%u\n",rc,ev.revents,sent,done,packets);return 10;}
  struct v4l2_plane plane={0};
  struct v4l2_buffer b={.memory=V4L2_MEMORY_MMAP,.length=1,.m.planes=&plane};
  if(ev.revents&POLLOUT){
    b.type=RAW; CALL(VIDIOC_DQBUF,&b);
    if(b.flags&V4L2_BUF_FLAG_ERROR)return 11;
    done++;if(sent<N)queue(&src,b.index,sent++);
    if(done==N){struct v4l2_encoder_cmd stop={.cmd=V4L2_ENC_CMD_STOP};CALL(VIDIOC_ENCODER_CMD,&stop);}
  }
  if(ev.revents&POLLIN){
    b.type=BITSTREAM;CALL(VIDIOC_DQBUF,&b);
    if(b.flags&V4L2_BUF_FLAG_ERROR||plane.bytesused>dst.bytes||plane.data_offset>plane.bytesused)return 12;
    unsigned len=plane.bytesused-plane.data_offset;
    if(len){if(fwrite((char*)dst.ptr[b.index]+plane.data_offset,1,len,f)!=len)return 13;packets++;}
    eos=(b.flags&V4L2_BUF_FLAG_LAST)!=0;
    if(!eos)queue(&dst,b.index,0);
  }
 }
 printf("input=%u done=%u packets=%u EOS=%d bytes=%ld\n",sent,done,packets,eos,ftell(f));
 CALL(VIDIOC_STREAMOFF,&src.type); CALL(VIDIOC_STREAMOFF,&dst.type);
 if(fclose(f))return 14;
 return close(fd)||done!=N||packets<N;
}
