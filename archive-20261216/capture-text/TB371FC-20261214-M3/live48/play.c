#include <aaudio/AAudio.h>
#include <stdint.h>
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
#include <time.h>
static double now(void){struct timespec t; if(clock_gettime(CLOCK_MONOTONIC,&t))exit(9);return t.tv_sec+1e-9*t.tv_nsec;}
static void check(int rc){if(rc<0){fprintf(stderr,"AAudio %s %d\n",AAudio_convertResultToText(rc),rc);exit(2);}}
int main(int argc,char **argv){
 if(argc!=2)return 1;
 int rate=atoi(argv[1]);if(rate!=48000&&rate!=44100)return 1;
 AAudioStreamBuilder *builder;AAudioStream *stream;
 check(AAudio_createStreamBuilder(&builder));
 AAudioStreamBuilder_setDirection(builder,AAUDIO_DIRECTION_OUTPUT);
 AAudioStreamBuilder_setSharingMode(builder,AAUDIO_SHARING_MODE_SHARED);
 AAudioStreamBuilder_setPerformanceMode(builder,AAUDIO_PERFORMANCE_MODE_NONE);
 AAudioStreamBuilder_setUsage(builder,AAUDIO_USAGE_MEDIA);
 AAudioStreamBuilder_setContentType(builder,AAUDIO_CONTENT_TYPE_MUSIC);
 AAudioStreamBuilder_setFormat(builder,AAUDIO_FORMAT_PCM_I16);
 AAudioStreamBuilder_setSampleRate(builder,rate);
 AAudioStreamBuilder_setChannelCount(builder,2);
 check(AAudioStreamBuilder_openStream(builder,&stream));
 check(AAudioStreamBuilder_delete(builder));
 if(AAudioStream_getSampleRate(stream)!=rate||AAudioStream_getChannelCount(stream)!=2||AAudioStream_getFormat(stream)!=AAUDIO_FORMAT_PCM_I16)return 3;
 printf("rate=%d burst=%d buffer=%d\n",rate,AAudioStream_getFramesPerBurst(stream),AAudioStream_getBufferSizeInFrames(stream));fflush(stdout);
 double start=now();check(AAudioStream_requestStart(stream));
 int16_t x[960];int block=rate/100; int base=-1;double worst=0.0;
 for(int i=0;i<700;i++){
   for(int f=0;f<block;f++){
      int n=i*block+f;
      double ramp=fmin(1.0,fmin(n,rate*7-1-n)/(0.08*rate));
      int16_t y=(int16_t)lrint(ramp*1000*sin(2*M_PI*660*n/rate));
      x[2*f]=y;x[2*f+1]=y;
   }
   double a=now();
   int r=AAudioStream_write(stream,x,block,5000000000LL);check(r);if(r!=block)return 4;
   if(i>=300)worst=fmax(worst,now()-a);
   if(i==299)base=AAudioStream_getXRunCount(stream);
   if(i%100==99){printf("%.3f sec=%d written=%lld read=%lld xrun=%d\n",now()-start,(i+1)/100,(long long)AAudioStream_getFramesWritten(stream),(long long)AAudioStream_getFramesRead(stream),AAudioStream_getXRunCount(stream));fflush(stdout);}
 }
 int end=AAudioStream_getXRunCount(stream);check(base);check(end);
 printf("late_xruns=%d max_write_ms=%.2f\n",end-base,worst*1000);
 check(AAudioStream_requestStop(stream));check(AAudioStream_close(stream));return 0;
}
