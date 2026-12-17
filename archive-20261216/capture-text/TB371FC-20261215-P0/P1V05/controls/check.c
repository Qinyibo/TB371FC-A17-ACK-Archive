// SPDX-License-Identifier: Apache-2.0
// Development-only, synthetic input, no camera, no audio or display.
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
#include <time.h>
#include <unistd.h>

#define SRC V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE
#define DST V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE
#define FRAME_LIMIT 90
static int fd;
static unsigned w,h,rows,pitch;
struct buf { uint8_t *p; unsigned size; };
struct queue { unsigned type,n; struct buf b[32]; };
static void check(int ok, const char *msg) {
    if (!ok) { fprintf(stderr, "invalid %s\n",msg);exit(2); }
}
static void die(const char *msg) { perror(msg);exit(1); }
#define IO(name, p) do { if (ioctl(fd,name,p)<0) die(#name); } while(0)
static int64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) die("clock");
    return t.tv_sec*1000LL+t.tv_nsec/1000000;
}
static void control(unsigned id,int val) {
    struct v4l2_control c={.id=id,.value=val};
    if (ioctl(fd,VIDIOC_S_CTRL,&c)<0){fprintf(stderr,"id=%x val=%d ",id,val);die("VIDIOC_S_CTRL");}
    IO(VIDIOC_G_CTRL,&c);
    check(c.value==val,"control readback");
}
static void format(unsigned type,unsigned fourcc) {
    struct v4l2_format f={.type=type};
    struct v4l2_pix_format_mplane *pix=&f.fmt.pix_mp;
    pix->width=w;pix->height=h;pix->pixelformat=fourcc;pix->field=V4L2_FIELD_NONE;
    pix->colorspace=V4L2_COLORSPACE_REC709;
    IO(VIDIOC_S_FMT,&f);
    printf("type=%u fmt=%.4s %ux%u stride=%u size=%u\n",type,(char*)&pix->pixelformat,
        pix->width,pix->height,pix->plane_fmt[0].bytesperline,pix->plane_fmt[0].sizeimage);
    check(pix->pixelformat==fourcc && pix->num_planes==1,"driver changed format");
    if (type==SRC) {
        rows=pix->height;pitch=pix->plane_fmt[0].bytesperline;
        check(rows>=h && pitch>=w && rows<=2176 && pitch<=4096,"source alignment");
    }
}
static void allocate(struct queue *q) {
    struct v4l2_requestbuffers r={.count=4,.type=q->type,.memory=V4L2_MEMORY_MMAP};
    IO(VIDIOC_REQBUFS,&r);
    check(r.count && r.count<=32,"buffer count");
    q->n=r.count;
    printf("buffers type=%u count=%u\n",q->type,q->n);
    for(unsigned i=0;i<q->n;i++) {
        struct v4l2_plane p={0};
        struct v4l2_buffer b={.type=q->type,.memory=r.memory,.index=i,.length=1,.m.planes=&p};
        IO(VIDIOC_QUERYBUF,&b);
        check(p.length && p.length<=32U*1024*1024,"plane size");
        q->b[i].size=p.length;
        q->b[i].p=mmap(NULL,p.length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,p.m.mem_offset);
        if(q->b[i].p==MAP_FAILED)die("mmap");
    }
}
static void queue(struct queue *q, unsigned i, unsigned frame) {
    check(i<q->n,"queue index");
    struct v4l2_plane p={.length=q->b[i].size};
    struct v4l2_buffer b={.type=q->type,.memory=V4L2_MEMORY_MMAP,.index=i,.length=1,.m.planes=&p};
    if (q->type==SRC) {
        const uint8_t bars[][3]={{60,102,240},{170,42,26},{32,240,118},{235,128,128}};
        unsigned ylen=rows*pitch;
        check(p.length>=ylen+ylen/2,"short NV12");
        uint8_t *a=q->b[i].p;
        memset(a,16,ylen);memset(a+ylen,128,p.length-ylen);
        for(unsigned k=0;k<4;k++) {
            const uint8_t *color=bars[(k+frame)%4];
            for(unsigned y=0;y<h;y++) memset(a+y*pitch+k*w/4,color[0],w/4);
            for(unsigned x=k*w/4;x<(k+1)*w/4;x+=2) {
                a[ylen+x]=color[1];a[ylen+x+1]=color[2];
            }
        }
        for(unsigned y=1;y<h/2;y++) memcpy(a+ylen+y*pitch,a+ylen,w);
        p.bytesused=p.length;b.field=V4L2_FIELD_NONE;
        b.timestamp.tv_sec=1+frame/30;b.timestamp.tv_usec=(frame%30)*1000000/30;
    }
    IO(VIDIOC_QBUF,&b);
}
static void finish(struct queue *q) {
    IO(VIDIOC_STREAMOFF,&q->type);
    for (unsigned i=0;i<q->n;i++)
        if(munmap(q->b[i].p,q->b[i].size))die("munmap");
}
int main(int argc,char **argv) {
    setvbuf(stdout,NULL,_IOLBF,0);
    check(argc==1||argc==4,"usage: venus-hevc [width height frames]");
    alarm(25);
    fd=open("/dev/video1",O_RDWR|O_NONBLOCK|O_CLOEXEC);
    if(fd<0)die("open Venus /dev/video1");
    struct v4l2_capability cap={0};IO(VIDIOC_QUERYCAP,&cap);
    printf("driver=%s card=%s flags=%x\n",cap.driver,cap.card,cap.device_caps);
    check(!strcmp((char*)cap.driver,"qcom-venus") && strstr((char*)cap.card,"encoder"),"not Venus encoder");
    int hevc=0;
    for(unsigned i=0;i<32;i++){
        struct v4l2_fmtdesc d={.index=i,.type=DST};
        if(ioctl(fd,VIDIOC_ENUM_FMT,&d)<0){if(errno==EINVAL)break;die("VIDIOC_ENUM_FMT");}
        printf("capture %.4s\n",(char*)&d.pixelformat);
        if(d.pixelformat==V4L2_PIX_FMT_HEVC)hevc=1;
    }
    check(hevc,"HEVC unavailable");
    if(argc==1){if(close(fd))die("close");return 0;}
    w=strtoul(argv[1],NULL,10);h=strtoul(argv[2],NULL,10);
    unsigned n=strtoul(argv[3],NULL,10);
    check(((w==1920&&h==1080)||(w==3840&&h==2160))&&n>0&&n<=FRAME_LIMIT,"dimensions/count");
    format(DST,V4L2_PIX_FMT_HEVC);format(SRC,V4L2_PIX_FMT_NV12);
    struct v4l2_selection crop={.type=V4L2_BUF_TYPE_VIDEO_OUTPUT,.target=V4L2_SEL_TGT_CROP,.r.width=w,.r.height=h};
    IO(VIDIOC_S_SELECTION,&crop);IO(VIDIOC_G_SELECTION,&crop);
    check(crop.r.width==w&&crop.r.height==h,"visible crop");
    struct v4l2_streamparm rate={.type=SRC,.parm.output.timeperframe={1,30}};
    IO(VIDIOC_S_PARM,&rate);
    control(V4L2_CID_MPEG_VIDEO_BITRATE,w==1920?8000000:18000000);
    struct queue in={.type=SRC},out={.type=DST};
    allocate(&in);allocate(&out);
    struct v4l2_control invalid={.id=V4L2_CID_MPEG_VIDEO_GOP_SIZE,.value=0};
    int rejected=ioctl(fd,VIDIOC_S_CTRL,&invalid);
    printf("negative GOP=0 rc=%d errno=%d\n",rejected,errno);
    check(rejected==-1 && errno==EINVAL,"GOP=0 was not rejected");
    struct v4l2_ext_control values[]={
        {.id=V4L2_CID_MPEG_VIDEO_FRAME_RC_ENABLE,.value=1},
        {.id=V4L2_CID_MPEG_VIDEO_HEVC_PROFILE,.value=V4L2_MPEG_VIDEO_HEVC_PROFILE_MAIN},
        {.id=V4L2_CID_MPEG_VIDEO_HEVC_LEVEL,.value=w==1920?V4L2_MPEG_VIDEO_HEVC_LEVEL_4_1:V4L2_MPEG_VIDEO_HEVC_LEVEL_5_1},
        {.id=V4L2_CID_MPEG_VIDEO_B_FRAMES,.value=0},
        {.id=V4L2_CID_MPEG_VIDEO_GOP_SIZE,.value=15},
        {.id=V4L2_CID_MPEG_VIDEO_HEADER_MODE,.value=V4L2_MPEG_VIDEO_HEADER_MODE_JOINED_WITH_1ST_FRAME}
    };
    struct v4l2_ext_control expected[6];memcpy(expected,values,sizeof(values));
    struct v4l2_ext_controls controls={.ctrl_class=V4L2_CTRL_CLASS_MPEG,.count=6,.controls=values};
    if(ioctl(fd,VIDIOC_S_EXT_CTRLS,&controls)<0){
        fprintf(stderr,"failed group index=%u ",controls.error_idx);die("VIDIOC_S_EXT_CTRLS");
    }
    IO(VIDIOC_G_EXT_CTRLS,&controls);
    for(unsigned j=0;j<controls.count;j++)check(values[j].value==expected[j].value,"control group readback");
    printf("positive EXT_CTRLS=6 readback=6\n");
    for(unsigned i=0;i<out.n;i++)queue(&out,i,0);
    unsigned sent=0,done=0,got=0;
    FILE *file=fopen("stream.hevc","wbx");if(!file)die("stream.hevc");
    int64_t start=now();
    for(;sent<n&&sent<in.n;sent++) queue(&in,sent,sent);
    IO(VIDIOC_STREAMON,&out.type);IO(VIDIOC_STREAMON,&in.type);
    int eos=0,stop=0;
    while(!eos) {
        check(now()-start<18000,"session deadline");
        struct pollfd pol={.fd=fd,.events=POLLIN|(done<sent?POLLOUT:0)};
        int r=poll(&pol,1,3000);
        if(r<0)die("poll");
        if(r==0 || pol.revents&(POLLERR|POLLNVAL|POLLHUP)){
            fprintf(stderr,"poll=%x sent=%u done=%u got=%u stop=%d\n",pol.revents,sent,done,got,stop);
            return 3;
        }
        for(int dst=1;dst>=0;dst--){
            if(!(pol.revents&(dst?POLLIN:POLLOUT)))continue;
            struct queue *q=dst?&out:&in;
            struct v4l2_plane p={0};
            struct v4l2_buffer b={.type=q->type,.memory=V4L2_MEMORY_MMAP,.length=1,.m.planes=&p};
            IO(VIDIOC_DQBUF,&b);
            check(b.index<q->n&&!(b.flags&V4L2_BUF_FLAG_ERROR),"bad dequeued buffer");
            if(dst){
                check(p.data_offset<=p.bytesused&&p.bytesused<=q->b[b.index].size,"bad output bounds");
                unsigned len=p.bytesused-p.data_offset;
                long long pts=b.timestamp.tv_sec*1000000LL+b.timestamp.tv_usec;
                printf("seq=%u bytes=%u pts=%lld flags=%x\n",b.sequence,len,pts,b.flags);
                if(len && fwrite(q->b[b.index].p+p.data_offset,1,len,file)!=len)die("fwrite");
                if(len && pts>0)got++;
                eos=!!(b.flags&V4L2_BUF_FLAG_LAST);
                if(!eos)queue(q,b.index,0);
            }else{
                done++;
                if(sent<n)queue(q,b.index,sent++);
            }
        }
        if(done==n && !stop){
            struct v4l2_encoder_cmd cmd={.cmd=V4L2_ENC_CMD_STOP};
            IO(VIDIOC_ENCODER_CMD,&cmd);stop=1;
        }
    }
    printf("EOS input=%u returned=%u output=%u visible=%ux%u ms=%lld\n",sent,done,got,w,h,(long long)(now()-start));
    finish(&in);finish(&out);
    if(fclose(file))die("fclose");
    if(close(fd))die("close");
    check(stop&&sent==n&&got==n&&done==n,"frame count or drain");
    return 0;
}
