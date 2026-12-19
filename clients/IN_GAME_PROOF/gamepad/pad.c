// Linux x86_64 test driver for the disposable API 30 emulator only.
#include <linux/uinput.h>
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
#include <stdlib.h>
#include <string.h>

static int fd;
static void check(int ok, const char *label) {
    if (!ok) { perror(label); exit(1); }
}
static void emit(int type, int code, int value) {
    struct input_event e = {.type=type, .code=code, .value=value};
    check(write(fd,&e,sizeof e)==sizeof e,"event");
}
static void press(int key) {
    emit(EV_KEY,key,1); emit(EV_SYN,SYN_REPORT,0); usleep(160000);
    emit(EV_KEY,key,0); emit(EV_SYN,SYN_REPORT,0); usleep(500000);
}
int main(void) {
    fd=open("/dev/uinput",O_WRONLY|O_NONBLOCK);
    check(fd>=0,"open emulator uinput");
    check(ioctl(fd,UI_SET_EVBIT,EV_KEY)==0,"keys");
    int keys[]={BTN_A,BTN_B,BTN_X,BTN_Y,BTN_TL,BTN_TR,BTN_START,BTN_SELECT,
                KEY_UP,KEY_RIGHT,KEY_DOWN,KEY_LEFT};
    for(unsigned i=0;i<sizeof keys/sizeof *keys;i++)
        check(ioctl(fd,UI_SET_KEYBIT,keys[i])==0,"key");
    check(ioctl(fd,UI_SET_EVBIT,EV_ABS)==0,"axes");
    struct uinput_user_dev pad={.name="Raft QA Controller",.id={BUS_USB,0x1234,0x5021,1}};
    for(int i=ABS_X;i<=ABS_Y;i++){
        check(ioctl(fd,UI_SET_ABSBIT,i)==0,"axis");
        pad.absmin[i]=-32768; pad.absmax[i]=32767; pad.absflat[i]=2048;
    }
    check(write(fd,&pad,sizeof pad)==sizeof pad,"descriptor");
    check(ioctl(fd,UI_DEV_CREATE)==0,"create");
    sleep(3);
    char cmd[32];
    while(fgets(cmd,sizeof cmd,stdin)){
        if(!strcmp(cmd,"down\n")) press(KEY_DOWN);
        else if(!strcmp(cmd,"up\n")) press(KEY_UP);
        else if(!strcmp(cmd,"left\n")) press(KEY_LEFT);
        else if(!strcmp(cmd,"right\n")) press(KEY_RIGHT);
        else if(!strcmp(cmd,"a\n")) press(BTN_A);
        else if(!strcmp(cmd,"b\n")) press(BTN_B);
        else return 2;
    }
    check(ioctl(fd,UI_DEV_DESTROY)==0,"destroy");
    close(fd);
    return 0;
}
