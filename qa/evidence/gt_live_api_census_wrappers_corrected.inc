VKAPI_ATTR VkResult VKAPI_CALL census_api_0(VkDevice h,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* a,VkDeviceMemory* out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkAllocateMemory>(dispatch,"vkAllocateMemory");
    hit(MEM_ALLOC);if(i&&i->pNext)hit(MEM_ALLOC_PNEXT);
    auto result=call(h,i,a,out);if(result==VK_SUCCESS)hit(MEM_ALLOC_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_1(VkDevice h,VkDeviceMemory m,const VkAllocationCallbacks* a){
    auto dispatch=dev(h);auto call=downstream<PFN_vkFreeMemory>(dispatch,"vkFreeMemory");
    hit(MEM_FREE);
    call(h,m,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_2(VkDevice h,const VkBufferCreateInfo* i,const VkAllocationCallbacks* a,VkBuffer* out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCreateBuffer>(dispatch,"vkCreateBuffer");
    hit(BUF_CREATE);if(i){if(i->usage&VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT)hit(BUF_UNIFORM);if(i->usage&VK_BUFFER_USAGE_STORAGE_BUFFER_BIT)hit(BUF_STORAGE);if(i->pNext)hit(BUF_PNEXT);}
    auto result=call(h,i,a,out);if(result==VK_SUCCESS)hit(BUF_CREATE_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_3(VkDevice h,VkBuffer b,const VkAllocationCallbacks* a){
    auto dispatch=dev(h);auto call=downstream<PFN_vkDestroyBuffer>(dispatch,"vkDestroyBuffer");
    hit(BUF_DESTROY);
    call(h,b,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_4(VkDevice h,VkBuffer b,VkDeviceMemory m,VkDeviceSize o){
    auto dispatch=dev(h);auto call=downstream<PFN_vkBindBufferMemory>(dispatch,"vkBindBufferMemory");
    hit(BUF_BIND);if(o)hit(BUF_BIND_NONZERO);
    auto result=call(h,b,m,o);if(result==VK_SUCCESS)hit(BUF_BIND_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_5(VkDevice h,VkDeviceMemory m,VkDeviceSize o,VkDeviceSize n,VkMemoryMapFlags f,void** out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkMapMemory>(dispatch,"vkMapMemory");
    hit(MAP);if(o)hit(MAP_NONZERO);if(n==VK_WHOLE_SIZE)hit(MAP_WHOLE);if(f)hit(MAP_FLAGS);
    auto result=call(h,m,o,n,f,out);if(result==VK_SUCCESS)hit(MAP_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_6(VkDevice h,VkDeviceMemory m){
    auto dispatch=dev(h);auto call=downstream<PFN_vkUnmapMemory>(dispatch,"vkUnmapMemory");
    hit(UNMAP);
    call(h,m);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_7(VkDevice h,uint32_t n,const VkMappedMemoryRange* r){
    auto dispatch=dev(h);auto call=downstream<PFN_vkFlushMappedMemoryRanges>(dispatch,"vkFlushMappedMemoryRanges");
    hit(FLUSH);hit(FLUSH_RANGES,n);
    auto result=call(h,n,r);if(result==VK_SUCCESS)hit(FLUSH_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_8(VkDevice h,uint32_t n,const VkMappedMemoryRange* r){
    auto dispatch=dev(h);auto call=downstream<PFN_vkInvalidateMappedMemoryRanges>(dispatch,"vkInvalidateMappedMemoryRanges");
    hit(INVALIDATE);hit(INVALIDATE_RANGES,n);
    auto result=call(h,n,r);if(result==VK_SUCCESS)hit(INVALIDATE_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_9(VkDevice h,const VkDescriptorSetLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorSetLayout* out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCreateDescriptorSetLayout>(dispatch,"vkCreateDescriptorSetLayout");
    hit(DSL_CREATE);if(i){if(i->pNext)hit(DSL_PNEXT);if(i->flags)hit(DSL_FLAGS);if(i->bindingCount>1)hit(DSL_MULTI_BINDINGS);if(i->bindingCount>4096||(i->bindingCount&&!i->pBindings))hit(OVERSIZE);else for(uint32_t k=0;k<i->bindingCount;k++){auto& b=i->pBindings[k];hit(DSL_BINDINGS);classify(b.descriptorType,false);if(b.descriptorCount>1)hit(DSL_ARRAY_BINDINGS);}}
    auto result=call(h,i,a,out);if(result==VK_SUCCESS)hit(DSL_CREATE_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_10(VkDevice h,VkDescriptorSetLayout x,const VkAllocationCallbacks* a){
    auto dispatch=dev(h);auto call=downstream<PFN_vkDestroyDescriptorSetLayout>(dispatch,"vkDestroyDescriptorSetLayout");
    hit(DSL_DESTROY);
    call(h,x,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_11(VkDevice h,const VkDescriptorPoolCreateInfo* i,const VkAllocationCallbacks* a,VkDescriptorPool* out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCreateDescriptorPool>(dispatch,"vkCreateDescriptorPool");
    hit(POOL_CREATE);if(i){if(i->pNext)hit(POOL_PNEXT);if(i->flags)hit(POOL_FLAGS);}
    auto result=call(h,i,a,out);if(result==VK_SUCCESS)hit(POOL_CREATE_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_12(VkDevice h,VkDescriptorPool p,const VkAllocationCallbacks* a){
    auto dispatch=dev(h);auto call=downstream<PFN_vkDestroyDescriptorPool>(dispatch,"vkDestroyDescriptorPool");
    hit(POOL_DESTROY);
    call(h,p,a);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_13(VkDevice h,VkDescriptorPool p,VkDescriptorPoolResetFlags f){
    auto dispatch=dev(h);auto call=downstream<PFN_vkResetDescriptorPool>(dispatch,"vkResetDescriptorPool");
    hit(POOL_RESET);
    auto result=call(h,p,f);if(result==VK_SUCCESS)hit(POOL_RESET_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_14(VkDevice h,const VkDescriptorSetAllocateInfo* i,VkDescriptorSet* out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkAllocateDescriptorSets>(dispatch,"vkAllocateDescriptorSets");
    hit(SET_ALLOC);if(i){hit(SET_ALLOC_COUNT,i->descriptorSetCount);if(i->descriptorSetCount>1)hit(SET_ALLOC_MULTI);if(i->pNext)hit(SET_ALLOC_PNEXT);}
    auto result=call(h,i,out);if(result==VK_SUCCESS)hit(SET_ALLOC_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_15(VkDevice h,VkDescriptorPool p,uint32_t n,const VkDescriptorSet* s){
    auto dispatch=dev(h);auto call=downstream<PFN_vkFreeDescriptorSets>(dispatch,"vkFreeDescriptorSets");
    hit(SET_FREE);hit(SET_FREE_COUNT,n);
    auto result=call(h,p,n,s);if(result==VK_SUCCESS)hit(SET_FREE_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_16(VkDevice h,uint32_t n,const VkWriteDescriptorSet* w,uint32_t k,const VkCopyDescriptorSet* c){
    auto dispatch=dev(h);auto call=downstream<PFN_vkUpdateDescriptorSets>(dispatch,"vkUpdateDescriptorSets");
    hit(UPDATE);if(n>4096||k>4096||(n&&!w)||(k&&!c))hit(OVERSIZE);else{for(uint32_t j=0;j<n;j++){auto& x=w[j];hit(WRITE_ROWS);classify(x.descriptorType,true);if(x.descriptorCount>1)hit(WRITE_ARRAY);if(x.dstArrayElement)hit(WRITE_NONZERO_ARRAY);if(x.pNext)hit(WRITE_PNEXT);}for(uint32_t j=0;j<k;j++){auto& x=c[j];hit(COPY_ROWS);if(x.descriptorCount>1)hit(COPY_ARRAY);if(x.pNext)hit(COPY_PNEXT);}}
    call(h,n,w,k,c);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_17(VkDevice h,const VkPipelineLayoutCreateInfo* i,const VkAllocationCallbacks* a,VkPipelineLayout* out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCreatePipelineLayout>(dispatch,"vkCreatePipelineLayout");
    hit(PL_CREATE);if(i){if(i->pNext)hit(PL_PNEXT);if(i->setLayoutCount>1)hit(PL_MULTI_SET);if(i->pushConstantRangeCount)hit(PL_PUSH_RANGE);}
    auto result=call(h,i,a,out);if(result==VK_SUCCESS)hit(PL_CREATE_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_18(VkDevice h,VkPipelineLayout l,const VkAllocationCallbacks* a){
    auto dispatch=dev(h);auto call=downstream<PFN_vkDestroyPipelineLayout>(dispatch,"vkDestroyPipelineLayout");
    hit(PL_DESTROY);
    call(h,l,a);
}
VKAPI_ATTR void VKAPI_CALL census_api_19(VkCommandBuffer h,VkPipelineBindPoint p,VkPipelineLayout l,uint32_t first,uint32_t n,const VkDescriptorSet* s,uint32_t nd,const uint32_t* d){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdBindDescriptorSets>(dispatch,"vkCmdBindDescriptorSets");
    hit(BIND_SETS);if(p==VK_PIPELINE_BIND_POINT_GRAPHICS)hit(BIND_GRAPHICS);else hit(BIND_OTHER);hit(BIND_SET_COUNT,n);hit(BIND_DYN_COUNT,nd);if(first)hit(BIND_FIRST_NONZERO);if(n>1)hit(BIND_MULTI_SET);if(nd)hit(BIND_HAS_DYN);
    call(h,p,l,first,n,s,nd,d);
}
VKAPI_ATTR void VKAPI_CALL census_api_20(VkCommandBuffer h,VkPipelineLayout l,VkShaderStageFlags st,uint32_t o,uint32_t n,const void* p){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdPushConstants>(dispatch,"vkCmdPushConstants");
    hit(PUSH_CONSTANTS);
    call(h,l,st,o,n,p);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_21(VkDevice h,const VkCommandBufferAllocateInfo* i,VkCommandBuffer* out){
    auto dispatch=dev(h);auto call=downstream<PFN_vkAllocateCommandBuffers>(dispatch,"vkAllocateCommandBuffers");
    hit(CMD_ALLOC);if(i){hit(CMD_ALLOC_COUNT,i->commandBufferCount);if(i->level==VK_COMMAND_BUFFER_LEVEL_SECONDARY)hit(CMD_ALLOC_SECONDARY);if(i->pNext)hit(CMD_ALLOC_PNEXT);}
    auto result=call(h,i,out);if(result==VK_SUCCESS)hit(CMD_ALLOC_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_22(VkCommandBuffer h,VkCommandBufferResetFlags f){
    auto dispatch=dev(h);auto call=downstream<PFN_vkResetCommandBuffer>(dispatch,"vkResetCommandBuffer");
    hit(CMD_RESET);
    auto result=call(h,f);if(result==VK_SUCCESS)hit(CMD_RESET_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_23(VkDevice h,VkCommandPool p,VkCommandPoolResetFlags f){
    auto dispatch=dev(h);auto call=downstream<PFN_vkResetCommandPool>(dispatch,"vkResetCommandPool");
    hit(CMD_POOL_RESET);
    auto result=call(h,p,f);if(result==VK_SUCCESS)hit(CMD_POOL_RESET_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_24(VkCommandBuffer h){
    auto dispatch=dev(h);auto call=downstream<PFN_vkEndCommandBuffer>(dispatch,"vkEndCommandBuffer");
    hit(CMD_END);
    auto result=call(h);if(result==VK_SUCCESS)hit(CMD_END_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_25(VkCommandBuffer h,uint32_t n,const VkCommandBuffer* c){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdExecuteCommands>(dispatch,"vkCmdExecuteCommands");
    hit(EXECUTE_SECONDARY);hit(EXECUTE_SECONDARY_COUNT,n);
    call(h,n,c);
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_26(VkQueue h,uint32_t n,const VkSubmitInfo* i,VkFence f){
    auto dispatch=dev(h);auto call=downstream<PFN_vkQueueSubmit>(dispatch,"vkQueueSubmit");
    hit(SUBMIT);if(f)hit(SUBMIT_FENCE);if(n>1)hit(SUBMIT_MULTI_BATCH);if(n>4096||(n&&!i))hit(OVERSIZE);else for(uint32_t j=0;j<n;j++){auto& x=i[j];hit(SUBMIT_BATCH);hit(SUBMIT_CMD_COUNT,x.commandBufferCount);if(x.commandBufferCount>1)hit(SUBMIT_MULTI_CMD);if(x.waitSemaphoreCount||x.signalSemaphoreCount)hit(SUBMIT_SEMAPHORES);if(x.pNext)hit(SUBMIT_PNEXT);}
    auto result=call(h,n,i,f);if(result==VK_SUCCESS)hit(SUBMIT_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_27(VkQueue h){
    auto dispatch=dev(h);auto call=downstream<PFN_vkQueueWaitIdle>(dispatch,"vkQueueWaitIdle");
    hit(QUEUE_IDLE);
    auto result=call(h);if(result==VK_SUCCESS)hit(QUEUE_IDLE_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_28(VkDevice h){
    auto dispatch=dev(h);auto call=downstream<PFN_vkDeviceWaitIdle>(dispatch,"vkDeviceWaitIdle");
    hit(DEVICE_IDLE);
    auto result=call(h);if(result==VK_SUCCESS)hit(DEVICE_IDLE_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_29(VkDevice h,uint32_t n,const VkFence* f,VkBool32 all,uint64_t timeout){
    auto dispatch=dev(h);auto call=downstream<PFN_vkWaitForFences>(dispatch,"vkWaitForFences");
    hit(WAIT_FENCES);
    auto result=call(h,n,f,all,timeout);if(result==VK_SUCCESS)hit(WAIT_FENCES_OK);return result;
}
VKAPI_ATTR VkResult VKAPI_CALL census_api_30(VkDevice h,uint32_t n,const VkFence* f){
    auto dispatch=dev(h);auto call=downstream<PFN_vkResetFences>(dispatch,"vkResetFences");
    hit(RESET_FENCES);
    auto result=call(h,n,f);if(result==VK_SUCCESS)hit(RESET_FENCES_OK);return result;
}
VKAPI_ATTR void VKAPI_CALL census_api_31(VkCommandBuffer h,VkBuffer s,VkBuffer d,uint32_t n,const VkBufferCopy* r){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdCopyBuffer>(dispatch,"vkCmdCopyBuffer");
    hit(COPY_BUFFER);
    call(h,s,d,n,r);
}
VKAPI_ATTR void VKAPI_CALL census_api_32(VkCommandBuffer h,VkBuffer d,VkDeviceSize o,VkDeviceSize n,const void* p){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdUpdateBuffer>(dispatch,"vkCmdUpdateBuffer");
    hit(UPDATE_BUFFER);
    call(h,d,o,n,p);
}
VKAPI_ATTR void VKAPI_CALL census_api_33(VkCommandBuffer h,VkBuffer d,VkDeviceSize o,VkDeviceSize n,uint32_t v){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdFillBuffer>(dispatch,"vkCmdFillBuffer");
    hit(FILL_BUFFER);
    call(h,d,o,n,v);
}
VKAPI_ATTR void VKAPI_CALL census_api_34(VkCommandBuffer h,VkBuffer b,VkDeviceSize o,uint32_t n,uint32_t s){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdDrawIndirect>(dispatch,"vkCmdDrawIndirect");
    hit(DRAW_INDIRECT);
    call(h,b,o,n,s);
}
VKAPI_ATTR void VKAPI_CALL census_api_35(VkCommandBuffer h,VkBuffer b,VkDeviceSize o,uint32_t n,uint32_t s){
    auto dispatch=dev(h);auto call=downstream<PFN_vkCmdDrawIndexedIndirect>(dispatch,"vkCmdDrawIndexedIndirect");
    hit(DRAW_INDEXED_INDIRECT);
    call(h,b,o,n,s);
}