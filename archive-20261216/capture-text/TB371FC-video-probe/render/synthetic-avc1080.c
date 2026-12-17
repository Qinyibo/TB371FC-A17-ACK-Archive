#include <media/NdkMediaCodec.h>
#include <media/NdkMediaFormat.h>
#include <media/NdkMediaMuxer.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
enum { W=1920,H=1080,FPS=15,N=60 };
int main(int argc,char **argv){
 if(argc!=2) return 2;
 int fd=open(argv[1],O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600); if(fd<0){perror("output");return 3;}
 AMediaMuxer *m=AMediaMuxer_new(fd,AMEDIAMUXER_OUTPUT_FORMAT_MPEG_4);
 AMediaCodec *c=AMediaCodec_createCodecByName("c2.android.avc.encoder");
 AMediaFormat *f=AMediaFormat_new(); if(!m||!c||!f)return 4;
 AMediaFormat_setString(f,AMEDIAFORMAT_KEY_MIME,"video/avc");
 AMediaFormat_setInt32(f,AMEDIAFORMAT_KEY_WIDTH,W); AMediaFormat_setInt32(f,AMEDIAFORMAT_KEY_HEIGHT,H);
 AMediaFormat_setInt32(f,AMEDIAFORMAT_KEY_COLOR_FORMAT,19);
 AMediaFormat_setInt32(f,AMEDIAFORMAT_KEY_FRAME_RATE,FPS);
 AMediaFormat_setInt32(f,AMEDIAFORMAT_KEY_I_FRAME_INTERVAL,1);
 AMediaFormat_setInt32(f,AMEDIAFORMAT_KEY_BIT_RATE,1400000);
 if(AMediaCodec_configure(c,f,NULL,NULL,AMEDIACODEC_CONFIGURE_FLAG_ENCODE)||AMediaCodec_start(c))return 5;
 int sent=0,got=0; ssize_t track=-1;
 for(int tries=0;tries<1200;tries++){
  if(sent<=N){
   ssize_t i=AMediaCodec_dequeueInputBuffer(c,5000);
   if(i>=0){
    size_t cap=0; uint8_t *in=AMediaCodec_getInputBuffer(c,i,&cap);
    if(!in||cap<W*H*3/2)return 6;
    for(int y=0;y<H;y++) for(int x=0;x<W;x++)in[y*W+x]=30+((x/160+y/120+sent/3)%7)*28;
    memset(in+W*H,70+sent%40,W*H/4); memset(in+W*H*5/4,170-sent%40,W*H/4);
    if(AMediaCodec_queueInputBuffer(c,i,0,sent<N?W*H*3/2:0,sent*1000000LL/FPS,sent<N?0:AMEDIACODEC_BUFFER_FLAG_END_OF_STREAM))return 7;
    sent++;
   }
  }
  AMediaCodecBufferInfo info;
  ssize_t o=AMediaCodec_dequeueOutputBuffer(c,&info,5000);
  if(o==AMEDIACODEC_INFO_OUTPUT_FORMAT_CHANGED){
   AMediaFormat* of=AMediaCodec_getOutputFormat(c);track=AMediaMuxer_addTrack(m,of);AMediaFormat_delete(of);
   if(track<0||AMediaMuxer_start(m))return 8;
  } else if(o>=0){
   size_t cap=0;uint8_t *out=AMediaCodec_getOutputBuffer(c,o,&cap);
   if(info.size>0 && !(info.flags&AMEDIACODEC_BUFFER_FLAG_CODEC_CONFIG)){
    if(track<0||!out||AMediaMuxer_writeSampleData(m,track,out,&info))return 9;
    got++;
   }
   AMediaCodec_releaseOutputBuffer(c,o,false);
   if(info.flags&AMEDIACODEC_BUFFER_FLAG_END_OF_STREAM)break;
  }
 }
 if(track<0||AMediaMuxer_stop(m))return 10;
 AMediaMuxer_delete(m);AMediaCodec_stop(c);AMediaCodec_delete(c);AMediaFormat_delete(f);close(fd);
 printf("SYNTHETIC_AVC_OK frames=%d %dx%d\n",got,W,H);return got==N?0:11;
}
