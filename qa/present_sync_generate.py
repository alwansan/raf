#!/usr/bin/env python3
"""Derive only the synchronization allocation and reuse path from pinned source."""
import hashlib
import subprocess
import sys
from pathlib import Path
p=Path(sys.argv[1])
subprocess.run([sys.executable,"qa/present_reuse_generate.py",str(p)],check=True)
source=p/"present_reuse.c"
original=source.read_bytes()
if hashlib.sha256(original).hexdigest()!="4ae91b52f7ba94cab487535c36e313d65f83f747d529129e44696ddd4afc4ff7":
    raise ValueError("accepted native derivation identity")
edits=[
  [
    "enum {MAX_IMAGES=16, FRAMES=12};",
    "enum {MAX_IMAGES=16, FRAMES=12, SLOTS=2};"
  ],
  [
    "    VkSemaphore available[FRAMES],done[FRAMES];\n    VkFence fences[FRAMES];\n    VkCommandBuffer commands[FRAMES];",
    "    VkSemaphore available[SLOTS],done[MAX_IMAGES];\n    VkFence fences[SLOTS];\n    VkCommandBuffer commands[SLOTS];\n    uint32_t slot_uses[SLOTS], image_uses[MAX_IMAGES];"
  ],
  [
    "        for(unsigned i=0;i<FRAMES;i++){\n            if(s.fences[i])vkDestroyFence(s.device,s.fences[i],NULL);\n            if(s.available[i])vkDestroySemaphore(s.device,s.available[i],NULL);\n            if(s.done[i])vkDestroySemaphore(s.device,s.done[i],NULL);\n        }",
    "        for(unsigned i=0;i<SLOTS;i++){\n            if(s.fences[i])vkDestroyFence(s.device,s.fences[i],NULL);\n            if(s.available[i])vkDestroySemaphore(s.device,s.available[i],NULL);\n        }\n        for(unsigned i=0;i<MAX_IMAGES;i++)if(s.done[i])vkDestroySemaphore(s.device,s.done[i],NULL);"
  ],
  [
    "VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=s.family};",
    "VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=s.family};"
  ],
  [
    ".commandBufferCount=FRAMES};",
    ".commandBufferCount=SLOTS};"
  ],
  [
    "    VkFenceCreateInfo fence={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};\n    for(unsigned i=0;i<FRAMES;i++){\n        CHECK(vkCreateSemaphore(s.device,&sem,NULL,&s.available[i]));CHECK(vkCreateSemaphore(s.device,&sem,NULL,&s.done[i]));\n        CHECK(vkCreateFence(s.device,&fence,NULL,&s.fences[i]));\n    }",
    "    VkFenceCreateInfo fence={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO,.flags=VK_FENCE_CREATE_SIGNALED_BIT};\n    for(unsigned i=0;i<SLOTS;i++){\n        CHECK(vkCreateSemaphore(s.device,&sem,NULL,&s.available[i]));\n        CHECK(vkCreateFence(s.device,&fence,NULL,&s.fences[i]));\n    }\n    for(unsigned i=0;i<s.image_count;i++)CHECK(vkCreateSemaphore(s.device,&sem,NULL,&s.done[i]));\n    LOG(\"VWS_CONFIG slots=%u acquire_semaphores=%u present_semaphores=%u fences=%u commands=%u\",(unsigned)SLOTS,(unsigned)SLOTS,s.image_count,(unsigned)SLOTS,(unsigned)SLOTS);"
  ],
  [
    "    uint32_t index=UINT32_MAX;\n    CHECK(vkAcquireNextImageKHR(s.device,s.swap,UINT64_C(5000000000),s.available[frame],VK_NULL_HANDLE,&index));NEED(index<s.image_count);\n    VkCommandBuffer cb=s.commands[frame];",
    "    const uint32_t slot=frame%SLOTS;\n    CHECK(vkWaitForFences(s.device,1,&s.fences[slot],VK_TRUE,UINT64_C(5000000000)));\n    uint32_t index=UINT32_MAX;\n    CHECK(vkAcquireNextImageKHR(s.device,s.swap,UINT64_C(5000000000),s.available[slot],VK_NULL_HANDLE,&index));NEED(index<s.image_count);\n    VkCommandBuffer cb=s.commands[slot];\n    CHECK(vkResetCommandBuffer(cb,0));"
  ],
  [
    "    VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.waitSemaphoreCount=1,.pWaitSemaphores=&s.available[frame],\n        .pWaitDstStageMask=&stage,.commandBufferCount=1,.pCommandBuffers=&cb,.signalSemaphoreCount=1,.pSignalSemaphores=&s.done[frame]};\n    CHECK(vkQueueSubmit(s.queue,1,&submit,s.fences[frame]));\n    VkPresentInfoKHR p={.sType=VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,.waitSemaphoreCount=1,.pWaitSemaphores=&s.done[frame],",
    "    // The acquire semaphore is waited on before signaling the per-image present semaphore.\n    // Reacquiring an image and waiting on its acquire semaphore orders the previous present wait.\n    VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.waitSemaphoreCount=1,.pWaitSemaphores=&s.available[slot],\n        .pWaitDstStageMask=&stage,.commandBufferCount=1,.pCommandBuffers=&cb,.signalSemaphoreCount=1,.pSignalSemaphores=&s.done[index]};\n    CHECK(vkResetFences(s.device,1,&s.fences[slot]));\n    CHECK(vkQueueSubmit(s.queue,1,&submit,s.fences[slot]));\n    VkPresentInfoKHR p={.sType=VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,.waitSemaphoreCount=1,.pWaitSemaphores=&s.done[index],"
  ],
  [
    "    CHECK(vkQueuePresentKHR(s.queue,&p));CHECK(vkWaitForFences(s.device,1,&s.fences[frame],VK_TRUE,UINT64_C(5000000000)));\n    s.next++;",
    "    CHECK(vkQueuePresentKHR(s.queue,&p));CHECK(vkWaitForFences(s.device,1,&s.fences[slot],VK_TRUE,UINT64_C(5000000000)));\n    LOG(\"VWS_SYNC frame=%u slot=%u image=%u prior_slot_uses=%u prior_image_uses=%u wait=0 reset_cmd=0 reset_fence=0\",frame,slot,index,s.slot_uses[slot],s.image_uses[index]);\n    s.slot_uses[slot]++;s.image_uses[index]++;\n    s.next++;"
  ]
]
value=original.decode()
for old,new in edits:
    if value.count(old)!=1:raise ValueError("sync edit anchor")
    value=value.replace(old,new)
restored=value
for old,new in reversed(edits):
    if restored.count(new)!=1:raise ValueError("sync reverse anchor")
    restored=restored.replace(new,old)
if restored.encode()!=original:raise ValueError("sync derivation not reversible")
(p/"present_sync.c").write_text(value)
print("VWS_DERIVATION_PASS edits=9 reversible=true")
