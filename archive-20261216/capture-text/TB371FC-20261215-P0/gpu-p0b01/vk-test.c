#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <vulkan/vulkan.h>
#include "compute.h"
#define V(op) do{VkResult r=(op);if(r!=VK_SUCCESS){fprintf(stderr,"line %d %s: %d\n",__LINE__,#op,r);return 1;}}while(0)
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000.+t.tv_nsec/1e6;}
int main(void){
 enum { N=262144, SZ=N*4 };
 VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="tb371fc-verify",.pEngineName="tb371fc-verify",.apiVersion=VK_API_VERSION_1_3};
 VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
 VkInstance inst;V(vkCreateInstance(&ci,NULL,&inst));uint32_t n=1;VkPhysicalDevice phy;
 V(vkEnumeratePhysicalDevices(inst,&n,&phy));if(n!=1)return 2;
 VkPhysicalDeviceProperties p;vkGetPhysicalDeviceProperties(phy,&p);
 printf("GPU %s API %u.%u.%u type=%u\n",p.deviceName,VK_VERSION_MAJOR(p.apiVersion),VK_VERSION_MINOR(p.apiVersion),VK_VERSION_PATCH(p.apiVersion),p.deviceType);
 if(p.apiVersion<VK_API_VERSION_1_3||p.deviceType!=VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU)return 3;
 VkQueueFamilyProperties fam[16];n=16;vkGetPhysicalDeviceQueueFamilyProperties(phy,&n,fam);uint32_t family=0;
 for(;family<n;family++)if((fam[family].queueFlags&3)==3)break;
 if(family==n)return 4;
 printf("graphics+compute queues=%u\n",fam[family].queueCount);
 float priority=1;VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
 VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.pQueueCreateInfos=&qi,.queueCreateInfoCount=1};
 VkDevice dev;V(vkCreateDevice(phy,&di,NULL,&dev));VkQueue q;vkGetDeviceQueue(dev,family,0,&q);
 VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=SZ,.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
 VkBuffer buf;V(vkCreateBuffer(dev,&bi,NULL,&buf));VkMemoryRequirements req;vkGetBufferMemoryRequirements(dev,buf,&req);
 VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(phy,&mp);uint32_t j=0;
 for(;j<mp.memoryTypeCount;j++)if((req.memoryTypeBits&(1u<<j))&&(mp.memoryTypes[j].propertyFlags&6)==6)break;
 if(j==mp.memoryTypeCount)return 5;
 VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=j};
 VkDeviceMemory mem;V(vkAllocateMemory(dev,&ai,NULL,&mem));V(vkBindBufferMemory(dev,buf,mem,0));void *mapped;V(vkMapMemory(dev,mem,0,SZ,0,&mapped));
 VkDescriptorSetLayoutBinding b={.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT};
 VkDescriptorSetLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=1,.pBindings=&b};VkDescriptorSetLayout sl;V(vkCreateDescriptorSetLayout(dev,&li,NULL,&sl));
 VkDescriptorPoolSize ps={VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1}; VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
 VkDescriptorPool pool; V(vkCreateDescriptorPool(dev,&pi,NULL,&pool));VkDescriptorSetAllocateInfo si={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&sl};
 VkDescriptorSet ds;V(vkAllocateDescriptorSets(dev,&si,&ds));VkDescriptorBufferInfo db={buf,0,SZ};
 VkWriteDescriptorSet wr={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=ds,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&db};vkUpdateDescriptorSets(dev,1,&wr,0,NULL);
 VkPushConstantRange range={VK_SHADER_STAGE_COMPUTE_BIT,0,4};
 VkPipelineLayoutCreateInfo pli={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&sl,.pushConstantRangeCount=1,.pPushConstantRanges=&range};
 VkPipelineLayout pl; V(vkCreatePipelineLayout(dev,&pli,NULL,&pl));
 VkShaderModuleCreateInfo smi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(code),.pCode=code};VkShaderModule sm;V(vkCreateShaderModule(dev,&smi,NULL,&sm));
 VkComputePipelineCreateInfo cp={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=sm,.pName="main"},.layout=pl};
 VkPipeline pipeline;V(vkCreateComputePipelines(dev,VK_NULL_HANDLE,1,&cp,NULL,&pipeline));
 VkCommandPoolCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT};
 VkCommandPool cpool;V(vkCreateCommandPool(dev,&pci,NULL,&cpool));VkCommandBufferAllocateInfo cbi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cpool,.commandBufferCount=1};
 VkCommandBuffer cmd;V(vkAllocateCommandBuffers(dev,&cbi,&cmd));
 VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;V(vkCreateFence(dev,&fi,NULL,&fence));
 VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
 VkSubmitInfo sub={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
 VkMemoryBarrier mb={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
 for(uint32_t seed=1;seed<=4;seed++){
  V(vkBeginCommandBuffer(cmd,&begin));vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&ds,0,NULL);
  vkCmdPushConstants(cmd,pl,VK_SHADER_STAGE_COMPUTE_BIT,0,4,&seed);vkCmdDispatch(cmd,N/128,1,1);
  vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&mb,0,NULL,0,NULL);
  V(vkEndCommandBuffer(cmd));double t=now();
  for(int z=0;z<64;z++){V(vkResetFences(dev,1,&fence));V(vkQueueSubmit(q,1,&sub,fence));V(vkWaitForFences(dev,1,&fence,VK_TRUE,3000000000ULL));}
  double dt=now()-t;uint32_t bad=0;
  for(uint32_t i=0;i<N;i++){uint32_t x=i^seed;for(int k=0;k<64;k++)x=(x*1664525u+1013904223u)^(x>>13);bad+=x!=((uint32_t*)mapped)[i];}
  printf("seed=%u dispatches=64 ms=%.2f checked=%u errors=%u\n",seed,dt,N,bad);if(bad)return 6;
 }
 vkDestroyFence(dev,fence,NULL);vkDestroyCommandPool(dev,cpool,NULL);vkDestroyPipeline(dev,pipeline,NULL);vkDestroyShaderModule(dev,sm,NULL);vkDestroyPipelineLayout(dev,pl,NULL);vkDestroyDescriptorPool(dev,pool,NULL);vkDestroyDescriptorSetLayout(dev,sl,NULL);vkUnmapMemory(dev,mem);vkDestroyBuffer(dev,buf,NULL);vkFreeMemory(dev,mem,NULL);vkDestroyDevice(dev,NULL);vkDestroyInstance(inst,NULL);return 0;
}
