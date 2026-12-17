#include <hardware/hwvulkan.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define VK(call) do { VkResult result=(call); if (result!=VK_SUCCESS) {fprintf(stderr,"%s: VkResult %d\n",#call,result);return 2;} } while(0)
#define LOAD(cmd) PFN_vk##cmd cmd=(PFN_vk##cmd)hal->GetInstanceProcAddr(inst,"vk"#cmd);if(!cmd){fprintf(stderr,"no vk"#cmd"\n");return 3;}
int main(int argc,char **argv) {
    if (argc!=4) return 1;
    void *so=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
    if (!so) {fprintf(stderr,"%s\n",dlerror());return 4;}
    hw_module_t *mod=dlsym(so,HAL_MODULE_INFO_SYM_AS_STR);
    if(!mod || strcmp(mod->id,HWVULKAN_HARDWARE_MODULE_ID)) return 5;
    hw_device_t *dev=NULL;
    int rc=mod->methods->open(mod,HWVULKAN_DEVICE_0,&dev);
    if(rc){fprintf(stderr,"open rc=%d\n",rc);return 6;}
    hwvulkan_device_t *hal=(hwvulkan_device_t *)dev;
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName=argv[2],.pEngineName=argv[2],.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst;
    VK(hal->CreateInstance(&ci,NULL,&inst));
    LOAD(EnumeratePhysicalDevices)
    LOAD(GetPhysicalDeviceQueueFamilyProperties2)
    LOAD(CreateDevice)
    LOAD(GetDeviceQueue)
    LOAD(CreateFence)
    LOAD(QueueSubmit)
    LOAD(WaitForFences)
    LOAD(DestroyFence)
    LOAD(DestroyDevice)
    LOAD(DestroyInstance)
    uint32_t n=1;
    VkPhysicalDevice gpu;
    VK(EnumeratePhysicalDevices(inst,&n,&gpu));
    if(n!=1)return 7;
    GetPhysicalDeviceQueueFamilyProperties2(gpu,&n,NULL);
    VkQueueFamilyProperties2 *fam=calloc(n,sizeof(*fam));
    if(!fam)return 8;
    for(unsigned i=0;i<n;i++)fam[i].sType=VK_STRUCTURE_TYPE_QUEUE_FAMILY_PROPERTIES_2;
    GetPhysicalDeviceQueueFamilyProperties2(gpu,&n,fam);
    unsigned g=0;
    while(g<n && !(fam[g].queueFamilyProperties.queueFlags&VK_QUEUE_GRAPHICS_BIT))g++;
    if(g==n)return 9;
    unsigned count=fam[g].queueFamilyProperties.queueCount;
    free(fam);
    printf("engine='%s' family=%u queues=%u\n",argv[2],g,count);
    if(count!=strtoul(argv[3],NULL,10) || count<1 || count>2)return 10;
    float pri[]={1.0f,1.0f};
    VkDeviceQueueCreateInfo qci={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=g,.queueCount=count,.pQueuePriorities=pri};
    VkDeviceCreateInfo dci={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qci};
    VkDevice device;
    VK(CreateDevice(gpu,&dci,NULL,&device));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VkQueue qs[2]={};
    VkFence fs[2]={};
    VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO};
    for(unsigned i=0;i<count;i++){
        GetDeviceQueue(device,g,i,&qs[i]);
        if(!qs[i] || (i && qs[i]==qs[0]))return 11;
        VK(CreateFence(device,&fi,NULL,&fs[i]));
        VK(QueueSubmit(qs[i],1,&submit,fs[i]));
    }
    VK(WaitForFences(device,count,fs,VK_TRUE,3000000000ULL));
    printf("queue submissions + fences=%u OK\n",count);
    for(unsigned i=0;i<count;i++)DestroyFence(device,fs[i],NULL);
    DestroyDevice(device,NULL);
    DestroyInstance(inst,NULL);
    return 0;
}
