#include <dlfcn.h>
int main(){
    void* handle=dlopen("/opt/gt-fft-layer/libGTfftCapture.so",RTLD_NOW|RTLD_LOCAL);
    if(!handle)return 20;
    auto self=reinterpret_cast<int(*)()>(dlsym(handle,"GTFFTBarrierSelfTest"));
    if(!self){dlclose(handle);return 21;}
    const int result=self();dlclose(handle);return result;
}
