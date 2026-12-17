"""Host-only: exercise the shipping USB Gadget transition code, no hardware or sysfs files."""
from pathlib import Path
import os, subprocess
header = r"""
#include <string>
#include <string_view>
#include <cassert>
#include <mutex>
#include <condition_variable>
#include <cerrno>
#include <cstdio>
using std::string;
enum class Status {ERROR,FUNCTIONS_APPLIED,FUNCTIONS_NOT_APPLIED};
struct F { enum {NONE=0,ADB=1,MTP=2,PTP=4}; };
struct BnUsbGadget {};
static bool present,ready,media,bound,busy;
static int writes;
#define access testControllerPresence
static int access(const char*,int) { if(!present){errno=ENOENT;return -1;}return 0; }
static bool failure(const string&) {return false;}
static bool disconnect(){bound=false;return true;}
static bool readValue(const string& p,string& value){
 if(p.ends_with("/UDC")) value=bound?"a600000.usb":"";
 else if(p.ends_with("ffs.adb/ready")) value=ready?"1":"0";
 else if(p.ends_with("ffs.mtp/ready")||p.ends_with("ffs.ptp/ready")) value=media?"1":"0";
 else return false;
 return true;
}
static bool setValue(const string& p,const string& v) {
 assert(p.ends_with("/UDC")&&v=="a600000.usb");
 ++writes;
 if(!present||busy){errno=EBUSY;return false;}
 bound=true;return true;
}
"""
tests = r"""
    void select(int index) {current=&profiles[index];state=reconcile();}
    Status status() {return state;}
};
int main(){
 Gadget g;
 ready=present=true;g.select(1);
 assert(bound&&writes==1);
 bound=false;present=false;g.endpointsChanged();
 if(OLD) {
    assert(writes==2 && g.status()==Status::ERROR);
    present=true;g.endpointsChanged();
    assert(!bound && g.status()==Status::ERROR);
    puts("OLD: EBUSY then next endpoint notification ignored");return 0;
 }
 assert(writes==1 && g.status()==Status::FUNCTIONS_NOT_APPLIED);
 present=true;g.endpointsChanged();assert(bound&&writes==2);
 g.endpointsChanged();assert(writes==2);
 bound=false;busy=true;g.endpointsChanged();assert(!bound && g.status()==Status::ERROR);
 busy=false;g.endpointsChanged();assert(bound&&writes==4);
 for(int i:{3,5}){
  for(int order:{0,1}){
   bound=ready=media=present=false;g.select(i);
   int before=writes;
   if(order==0)present=true;else ready=true;
   g.endpointsChanged();assert(!bound&&writes==before);
   present=ready=true;g.endpointsChanged();assert(!bound&&writes==before);
   media=true;g.endpointsChanged();assert(bound&&writes==before+1);
   ready=false;g.endpointsChanged();assert(!bound);
   ready=true;g.endpointsChanged();assert(bound&&writes==before+2);
  }
 }
 bound=false;g.select(0);g.endpointsChanged();assert(!bound);
 puts("UG03: device-host-device, duplicate notification, concurrent busy, ADB, MTP+ADB, PTP+ADB, descriptor close and NONE passed");
}
"""
for old,src in ((1,Path(os.environ['G0'])/'UsbGadget.cpp'),(0,Path('UsbGadget.cpp'))):
    text=src.read_text()
    pre=text[text.index('constexpr char root'):text.index('bool failure(')]
    body=text[text.index('class Gadget final'):text.index('    ScopedAStatus setCurrentUsbFunctions')]
    file=Path('check-'+str(old)+'.cc')
    file.write_text(header+pre+body+tests)
    subprocess.run(['clang++','-std=c++20','-O1','-g','-Wall','-Werror','-Wno-unused-const-variable','-Wno-unused-function','-fsanitize=address,undefined','-fno-sanitize-recover=all','-DOLD='+str(old),str(file),'-o',file.stem],check=True)
    subprocess.run(['./'+file.stem],check=True)
