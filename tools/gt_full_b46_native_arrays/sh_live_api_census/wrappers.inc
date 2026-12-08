VKAPI_ATTR VkResult VKAPI_CALL census_api_0(VkDevice h,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* a,VkDeviceMemory* out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkAllocateMemory>(census_device,"vkAllocateMemory");
    hit(MEM_ALLOC);if(i&&i->pNext)hit(MEM_ALLOC_PNEXT);
    auto census_result=census_next(h,i,a,out);if(census_result==VK_SUCCESS)hit(MEM_ALLOC_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_1(VkDevice h,VkDeviceMemory m,const VkAllocationCallbacks* a){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkFreeMemory>(census_device,"vkFreeMemory");
    hit(MEM_FREE);
    census_next(h,m,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_2(VkDevice h,const VkBufferCreateInfo* i,const VkAllocationCallbacks* a,VkBuffer* out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCreateBuffer>(census_device,"vkCreateBuffer");
    hit(BUF_CREATE);if(i){if(i->usage&VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT)hit(BUF_UNIFORM);if(i->usage&VK_BUFFER_USAGE_STORAGE_BUFFER_BIT)hit(BUF_STORAGE);if(i->pNext)hit(BUF_PNEXT);}
    auto census_result=census_next(h,i,a,out);if(census_result==VK_SUCCESS)hit(BUF_CREATE_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_3(VkDevice h,VkBuffer b,const VkAllocationCallbacks* a){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkDestroyBuffer>(census_device,"vkDestroyBuffer");
    hit(BUF_DESTROY);
    census_next(h,b,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_4(VkDevice h,VkBuffer b,VkDeviceMemory m,VkDeviceSize o){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkBindBufferMemory>(census_device,"vkBindBufferMemory");
    hit(BUF_BIND);if(o)hit(BUF_BIND_NONZERO);
    auto census_result=census_next(h,b,m,o);if(census_result==VK_SUCCESS)hit(BUF_BIND_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_5(VkDevice h,VkDeviceMemory m,VkDeviceSize o,VkDeviceSize n,VkMemoryMapFlags f,void** out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkMapMemory>(census_device,"vkMapMemory");
    hit(MAP);if(o)hit(MAP_NONZERO);if(n==VK_WHOLE_SIZE)hit(MAP_WHOLE);if(f)hit(MAP_FLAGS);
    auto census_result=census_next(h,m,o,n,f,out);if(census_result==VK_SUCCESS)hit(MAP_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_6(VkDevice h,VkDeviceMemory m){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkUnmapMemory>(census_device,"vkUnmapMemory");
    hit(UNMAP);
    census_next(h,m);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_7(VkDevice h,uint32_t n,const VkMappedMemoryRange* r){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkFlushMappedMemoryRanges>(census_device,"vkFlushMappedMemoryRanges");
    hit(FLUSH);hit(FLUSH_RANGES,n);
    auto census_result=census_next(h,n,r);if(census_result==VK_SUCCESS)hit(FLUSH_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_8(VkDevice h,uint32_t n,const VkMappedMemoryRange* r){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkInvalidateMappedMemoryRanges>(census_device,"vkInvalidateMappedMemoryRanges");
    hit(INVALIDATE);hit(INVALIDATE_RANGES,n);
    auto census_result=census_next(h,n,r);if(census_result==VK_SUCCESS)hit(INVALIDATE_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_9(VkDevice h,const VkDescriptorSetLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorSetLayout* out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCreateDescriptorSetLayout>(census_device,"vkCreateDescriptorSetLayout");
    hit(DSL_CREATE);if(i){if(i->pNext)hit(DSL_PNEXT);if(i->flags)hit(DSL_FLAGS);if(i->bindingCount>1)hit(DSL_MULTI_BINDINGS);if(i->bindingCount>4096||(i->bindingCount&&!i->pBindings))hit(OVERSIZE);else for(uint32_t k=0;k<i->bindingCount;k++){auto& b=i->pBindings[k];hit(DSL_BINDINGS);classify(b.descriptorType,false);if(b.descriptorCount>1)hit(DSL_ARRAY_BINDINGS);}}
    auto census_result=census_next(h,i,a,out);if(census_result==VK_SUCCESS)hit(DSL_CREATE_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_10(VkDevice h,VkDescriptorSetLayout x,const VkAllocationCallbacks* a){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkDestroyDescriptorSetLayout>(census_device,"vkDestroyDescriptorSetLayout");
    hit(DSL_DESTROY);
    census_next(h,x,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_11(VkDevice h,const VkDescriptorPoolCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorPool* out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCreateDescriptorPool>(census_device,"vkCreateDescriptorPool");
    hit(POOL_CREATE);if(i){if(i->pNext)hit(POOL_PNEXT);if(i->flags)hit(POOL_FLAGS);}
    auto census_result=census_next(h,i,a,out);if(census_result==VK_SUCCESS)hit(POOL_CREATE_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_12(VkDevice h,VkDescriptorPool p,const VkAllocationCallbacks* a){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkDestroyDescriptorPool>(census_device,"vkDestroyDescriptorPool");
    hit(POOL_DESTROY);
    census_next(h,p,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_13(VkDevice h,VkDescriptorPool p,VkDescriptorPoolResetFlags f){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkResetDescriptorPool>(census_device,"vkResetDescriptorPool");
    hit(POOL_RESET);
    auto census_result=census_next(h,p,f);if(census_result==VK_SUCCESS)hit(POOL_RESET_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_14(VkDevice h,const VkDescriptorSetAllocateInfo* i,VkDescriptorSet* out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkAllocateDescriptorSets>(census_device,"vkAllocateDescriptorSets");
    hit(SET_ALLOC);if(i){hit(SET_ALLOC_COUNT,i->descriptorSetCount);if(i->descriptorSetCount>1)hit(SET_ALLOC_MULTI);if(i->pNext)hit(SET_ALLOC_PNEXT);}
    auto census_result=census_next(h,i,out);if(census_result==VK_SUCCESS)hit(SET_ALLOC_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_15(VkDevice h,VkDescriptorPool p,uint32_t n,const VkDescriptorSet* s){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkFreeDescriptorSets>(census_device,"vkFreeDescriptorSets");
    hit(SET_FREE);hit(SET_FREE_COUNT,n);
    auto census_result=census_next(h,p,n,s);if(census_result==VK_SUCCESS)hit(SET_FREE_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_16(VkDevice h,uint32_t n,const VkWriteDescriptorSet* w,uint32_t k,const VkCopyDescriptorSet* c){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkUpdateDescriptorSets>(census_device,"vkUpdateDescriptorSets");
    hit(UPDATE);if(n>4096||k>4096||(n&&!w)||(k&&!c))hit(OVERSIZE);else{for(uint32_t j=0;j<n;j++){auto& x=w[j];hit(WRITE_ROWS);classify(x.descriptorType,true);if(x.descriptorCount>1)hit(WRITE_ARRAY);if(x.dstArrayElement)hit(WRITE_NONZERO_ARRAY);if(x.pNext)hit(WRITE_PNEXT);}for(uint32_t j=0;j<k;j++){auto& x=c[j];hit(COPY_ROWS);if(x.descriptorCount>1)hit(COPY_ARRAY);if(x.pNext)hit(COPY_PNEXT);}}
    census_next(h,n,w,k,c);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_17(VkDevice h,const VkPipelineLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkPipelineLayout* out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCreatePipelineLayout>(census_device,"vkCreatePipelineLayout");
    hit(PL_CREATE);if(i){if(i->pNext)hit(PL_PNEXT);if(i->setLayoutCount>1)hit(PL_MULTI_SET);if(i->pushConstantRangeCount)hit(PL_PUSH_RANGE);}
    auto census_result=census_next(h,i,a,out);if(census_result==VK_SUCCESS)hit(PL_CREATE_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_18(VkDevice h,VkPipelineLayout l,const VkAllocationCallbacks* a){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkDestroyPipelineLayout>(census_device,"vkDestroyPipelineLayout");
    hit(PL_DESTROY);
    census_next(h,l,a);
}
VKAPI_ATTR void VKAPI_CALL census_api_19(VkCommandBuffer h,VkPipelineBindPoint p,VkPipelineLayout l,uint32_t first,uint32_t n,const VkDescriptorSet* s,uint32_t nd,const uint32_t* d){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdBindDescriptorSets>(census_device,"vkCmdBindDescriptorSets");
    hit(BIND_SETS);if(p==VK_PIPELINE_BIND_POINT_GRAPHICS)hit(BIND_GRAPHICS);else hit(BIND_OTHER);hit(BIND_SET_COUNT,n);hit(BIND_DYN_COUNT,nd);if(first)hit(BIND_FIRST_NONZERO);if(n>1)hit(BIND_MULTI_SET);if(nd)hit(BIND_HAS_DYN);
    census_next(h,p,l,first,n,s,nd,d);
}
VKAPI_ATTR void VKAPI_CALL census_api_20(VkCommandBuffer h,VkPipelineLayout l,VkShaderStageFlags st,uint32_t o,uint32_t n,const void* p){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdPushConstants>(census_device,"vkCmdPushConstants");
    hit(PUSH_CONSTANTS);
    census_next(h,l,st,o,n,p);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_21(VkDevice h,const VkCommandBufferAllocateInfo* i,VkCommandBuffer* out){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkAllocateCommandBuffers>(census_device,"vkAllocateCommandBuffers");
    hit(CMD_ALLOC);if(i){hit(CMD_ALLOC_COUNT,i->commandBufferCount);if(i->level==VK_COMMAND_BUFFER_LEVEL_SECONDARY)hit(CMD_ALLOC_SECONDARY);if(i->pNext)hit(CMD_ALLOC_PNEXT);}
    auto census_result=census_next(h,i,out);if(census_result==VK_SUCCESS)hit(CMD_ALLOC_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_22(VkCommandBuffer h,VkCommandBufferResetFlags f){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkResetCommandBuffer>(census_device,"vkResetCommandBuffer");
    hit(CMD_RESET);
    auto census_result=census_next(h,f);if(census_result==VK_SUCCESS)hit(CMD_RESET_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_23(VkDevice h,VkCommandPool p,VkCommandPoolResetFlags f){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkResetCommandPool>(census_device,"vkResetCommandPool");
    hit(CMD_POOL_RESET);
    auto census_result=census_next(h,p,f);if(census_result==VK_SUCCESS)hit(CMD_POOL_RESET_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_24(VkCommandBuffer h){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkEndCommandBuffer>(census_device,"vkEndCommandBuffer");
    hit(CMD_END);
    auto census_result=census_next(h);if(census_result==VK_SUCCESS)hit(CMD_END_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_25(VkCommandBuffer h,uint32_t n,const VkCommandBuffer* c){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdExecuteCommands>(census_device,"vkCmdExecuteCommands");
    hit(EXECUTE_SECONDARY);hit(EXECUTE_SECONDARY_COUNT,n);
    census_next(h,n,c);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_26(VkQueue h,uint32_t n,const VkSubmitInfo* i,VkFence f){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkQueueSubmit>(census_device,"vkQueueSubmit");
    hit(SUBMIT);if(f)hit(SUBMIT_FENCE);if(n>1)hit(SUBMIT_MULTI_BATCH);if(n>4096||(n&&!i))hit(OVERSIZE);else for(uint32_t j=0;j<n;j++){auto& x=i[j];hit(SUBMIT_BATCH);hit(SUBMIT_CMD_COUNT,x.commandBufferCount);if(x.commandBufferCount>1)hit(SUBMIT_MULTI_CMD);if(x.waitSemaphoreCount||x.signalSemaphoreCount)hit(SUBMIT_SEMAPHORES);if(x.pNext)hit(SUBMIT_PNEXT);}
    auto census_result=census_next(h,n,i,f);if(census_result==VK_SUCCESS)hit(SUBMIT_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_27(VkQueue h){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkQueueWaitIdle>(census_device,"vkQueueWaitIdle");
    hit(QUEUE_IDLE);
    auto census_result=census_next(h);if(census_result==VK_SUCCESS)hit(QUEUE_IDLE_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_28(VkDevice h){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkDeviceWaitIdle>(census_device,"vkDeviceWaitIdle");
    hit(DEVICE_IDLE);
    auto census_result=census_next(h);if(census_result==VK_SUCCESS)hit(DEVICE_IDLE_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_29(VkDevice h,uint32_t n,const VkFence* f,VkBool32 all,uint64_t timeout){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkWaitForFences>(census_device,"vkWaitForFences");
    hit(WAIT_FENCES);
    auto census_result=census_next(h,n,f,all,timeout);if(census_result==VK_SUCCESS)hit(WAIT_FENCES_OK);return census_result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_30(VkDevice h,uint32_t n,const VkFence* f){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkResetFences>(census_device,"vkResetFences");
    hit(RESET_FENCES);
    auto census_result=census_next(h,n,f);if(census_result==VK_SUCCESS)hit(RESET_FENCES_OK);return census_result;
}
VKAPI_ATTR void VKAPI_CALL census_api_31(VkCommandBuffer h,VkBuffer s,VkBuffer d,uint32_t n,const VkBufferCopy* r){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdCopyBuffer>(census_device,"vkCmdCopyBuffer");
    hit(COPY_BUFFER);
    census_next(h,s,d,n,r);
}
VKAPI_ATTR void VKAPI_CALL census_api_32(VkCommandBuffer h,VkBuffer d,VkDeviceSize o,VkDeviceSize n,const void* p){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdUpdateBuffer>(census_device,"vkCmdUpdateBuffer");
    hit(UPDATE_BUFFER);
    census_next(h,d,o,n,p);
}
VKAPI_ATTR void VKAPI_CALL census_api_33(VkCommandBuffer h,VkBuffer d,VkDeviceSize o,VkDeviceSize n,uint32_t v){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdFillBuffer>(census_device,"vkCmdFillBuffer");
    hit(FILL_BUFFER);
    census_next(h,d,o,n,v);
}
VKAPI_ATTR void VKAPI_CALL census_api_34(VkCommandBuffer h,VkBuffer b,VkDeviceSize o,uint32_t n,uint32_t s){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdDrawIndirect>(census_device,"vkCmdDrawIndirect");
    hit(DRAW_INDIRECT);
    census_next(h,b,o,n,s);
}
VKAPI_ATTR void VKAPI_CALL census_api_35(VkCommandBuffer h,VkBuffer b,VkDeviceSize o,uint32_t n,uint32_t s){
    auto census_device=dev(h);auto census_next=downstream<PFN_vkCmdDrawIndexedIndirect>(census_device,"vkCmdDrawIndexedIndirect");
    hit(DRAW_INDEXED_INDIRECT);
    census_next(h,b,o,n,s);
}