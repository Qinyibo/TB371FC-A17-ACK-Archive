from pathlib import Path
s=Path('TimedDecode.java').read_text().replace('import android.graphics.ImageFormat;','import android.view.Surface;\nimport android.view.SurfaceControl;').replace('class TimedDecode','class ScreenDecode')
a=s.index('            try (ImageReader')
b=s.index('                MediaCodec c',a)
s=s[:a]+'''            SurfaceControl layer = new SurfaceControl.Builder().setName("TB371FC-VenusScreen")
                    .setBufferSize(w,height).setOpaque(true).build();
            Surface surface = new Surface(layer);
            try (SurfaceControl.Transaction tx = new SurfaceControl.Transaction()) {
                float scale=1840f/w;
                tx.setLayer(layer, 100000).setPosition(layer,0,(2944-height*scale)/2)
                    .setScale(layer,scale,scale).setVisibility(layer,true).apply();
                int[] rendered={0};
                long[] stamps=new long[total], presentation=new long[total];
                CountDownLatch last=new CountDownLatch(1);
'''+s[b:]
s=s.replace('c.configure(fmt,reader.getSurface(),null,0);','''c.configure(fmt,surface,null,0);
                    c.setOnFrameRenderedListener((codec,pts,ns)->{
                        if(pts<0||pts==Long.MAX_VALUE)return;
                        int idx=rendered[0]++;
                        if(idx<total){stamps[idx]=ns;presentation[idx]=pts;}
                        if(pts==Math.round((total-1)*1e6/fps))last.countDown();
                    },h);''')
a=s.index('                            if (out==0)')
b=s.index('                            lastProgress=',a)
s=s[:a]+'''                            if (out==0) epoch=System.nanoTime()/1000000+50;
                            long target=epoch+Math.round(pts/1000.0);
                            long advance=target-40-System.nanoTime()/1000000;
                            if(advance>0){
                                CountDownLatch due=new CountDownLatch(1);
                                require(h.postDelayed(due::countDown,advance) && due.await(2,TimeUnit.SECONDS),"clock");
                            }
                            c.releaseOutputBuffer(idx, epoch*1000000+pts*1000);
'''+s[b:]
s=s.replace('delay[out]=lastProgress-target;', 'delay[out]=System.nanoTime()/1000000-target;')
s=s.replace('require(eos && in==total && out==total && frames.availablePermits()==0, "EOS "+in+"/"+out);','''require(eos && in==total && out==total,"EOS "+in+"/"+out);
                            boolean seen=last.await(3,TimeUnit.SECONDS);
                            int rc=rendered[0];
                            System.out.println("EOS input="+in+" decoded="+out+" rendered="+rc+" last="+seen);
                            require(rc>1 && rc<=total && seen,"missing render callback");
                            for(int j=1;j<rc;j++){
                                require(presentation[j]>presentation[j-1],"non-monotonic pts");
                            }
                            System.out.println("callback fps="+((rc-1)*1e9/(stamps[rc-1]-stamps[0]))+" skipped="+(total-rc));''')
s=s.replace('System.out.println("PASS frames="+out','System.out.println("decoded frames="+out').replace('+" luma="+checksum','')
s=s.replace('            }\n        } finally { ex.release(); }','            } finally {surface.release();layer.release();}\n        } finally { ex.release(); }')
Path("ScreenDecode.java").write_text(s)
