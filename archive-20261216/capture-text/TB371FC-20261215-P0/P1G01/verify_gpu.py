from pathlib import Path
import json,sys
d,=json.loads(Path(sys.argv[1]).read_text())['devices']
p=d['properties']
assert p['deviceType']==1 and p['deviceName'].startswith('Turnip Adreno (TM) 650')
assert p['apiVersion']>=0x403000
ext={e['extensionName'] for e in d['extensions']}
for name in ['VK_ANDROID_external_memory_android_hardware_buffer','VK_KHR_external_semaphore_fd','VK_KHR_external_fence_fd','VK_KHR_variable_pointers']:
 assert name in ext,name
for kind,bit in [('Fence',8),('Semaphore',16)]:
 sync=dict(d['external'+kind+'Properties'])[bit]
 assert int(sync['compatibleHandleTypes']) & bit and int(sync['external'+kind+'Features'])&3==3
print('Vulkan 1.3 AHB external sync handle import/export OK',int(p['apiVersion']))
assert d['samplerYcbcrConversionFeatures']['samplerYcbcrConversion']==1
features='textureCompressionETC2 fullDrawIndexUint32 imageCubeArray independentBlend geometryShader tessellationShader sampleRateShading textureCompressionASTC_LDR fragmentStoresAndAtomics shaderImageGatherExtended shaderUniformBufferArrayDynamicIndexing shaderSampledImageArrayDynamicIndexing'.split()
for feature in features:assert d['features'][feature]==1,feature
print('YCbCr and Vulkan level 1 features',len(features))
assert d['variablePointersFeatures']['variablePointers']==1
assert p['limits']['maxPerStageDescriptorStorageBuffers']>=16
print('Compute level 0, maxPerStageDescriptorStorageBuffers',int(p['limits']['maxPerStageDescriptorStorageBuffers']))
