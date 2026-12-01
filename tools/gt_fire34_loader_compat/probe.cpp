// Authored Vulkan loader probe; no Unity/game data.
#include <vulkan/vulkan.h>
#include <cstdio>
#include <vector>
static void phase(const char* p) { std::printf("GT_PROBE_PHASE=%s\n",p); std::fflush(stdout); }
int main() {
    VkApplicationInfo app{}; app.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO;
    app.pApplicationName="GT authored loader probe"; app.apiVersion=VK_API_VERSION_1_1;
    VkInstanceCreateInfo ci{}; ci.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO; ci.pApplicationInfo=&app;
    VkInstance instance=VK_NULL_HANDLE;
    phase("create_instance");
    if(vkCreateInstance(&ci,nullptr,&instance)!=VK_SUCCESS)return 2;
    phase("physical_device_count");
    uint32_t n=0;
    if(vkEnumeratePhysicalDevices(instance,&n,nullptr)!=VK_SUCCESS||!n||n>16)return 3;
    std::vector<VkPhysicalDevice> devices(n);
    phase("physical_device_list");
    if(vkEnumeratePhysicalDevices(instance,&n,devices.data())!=VK_SUCCESS||!n)return 4;
    VkPhysicalDevice p=devices[0]; VkPhysicalDeviceProperties props{};
    phase("properties"); vkGetPhysicalDeviceProperties(p,&props);
    if(props.deviceType!=VK_PHYSICAL_DEVICE_TYPE_CPU)return 5;
    std::puts("GT_PROBE_CPU=1");std::fflush(stdout);
    VkPhysicalDeviceProperties2 props2{}; props2.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2;
    phase("properties2"); vkGetPhysicalDeviceProperties2(p,&props2);
    if(props2.properties.deviceType!=VK_PHYSICAL_DEVICE_TYPE_CPU)return 6;
    VkPhysicalDeviceFeatures2 features{}; features.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2;
    phase("features2"); vkGetPhysicalDeviceFeatures2(p,&features);
    uint32_t ext=0;
    phase("device_extension_count");
    if(vkEnumerateDeviceExtensionProperties(p,nullptr,&ext,nullptr)!=VK_SUCCESS||ext>4096)return 7;
    std::vector<VkExtensionProperties> extensions(ext);
    phase("device_extension_list");
    if(ext&&vkEnumerateDeviceExtensionProperties(p,nullptr,&ext,extensions.data())!=VK_SUCCESS)return 8;
    uint32_t queues=0;
    phase("queue_family_count"); vkGetPhysicalDeviceQueueFamilyProperties(p,&queues,nullptr);
    if(!queues||queues>256)return 9;
    std::vector<VkQueueFamilyProperties> families(queues);
    phase("queue_family_list"); vkGetPhysicalDeviceQueueFamilyProperties(p,&queues,families.data());
    if(!queues)return 10;
    phase("destroy_instance"); vkDestroyInstance(instance,nullptr);
    phase("complete"); return 0;
}
