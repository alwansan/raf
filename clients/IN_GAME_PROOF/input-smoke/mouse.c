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
int main(int argc, char **argv) {
    int hold=argc==2 && !strcmp(argv[1],"hold");
    if(argc!=1 && !hold) return 2;
    fd=open("/dev/uinput",O_WRONLY|O_NONBLOCK);
    check(fd>=0,"open emulator uinput");
    check(ioctl(fd,UI_SET_EVBIT,EV_KEY)==0,"keys");
    check(ioctl(fd,UI_SET_KEYBIT,BTN_LEFT)==0,"left");
    check(ioctl(fd,UI_SET_KEYBIT,BTN_RIGHT)==0,"right");
    check(ioctl(fd,UI_SET_EVBIT,EV_REL)==0,"relative");
    check(ioctl(fd,UI_SET_RELBIT,REL_X)==0,"x");
    check(ioctl(fd,UI_SET_RELBIT,REL_Y)==0,"y");
    struct uinput_user_dev mouse={.name="Raft QA Mouse",.id={BUS_USB,0x1234,0x5022,1}};
    check(write(fd,&mouse,sizeof mouse)==sizeof mouse,"descriptor");
    check(ioctl(fd,UI_DEV_CREATE)==0,"create");
    sleep(3);
    emit(EV_REL,REL_X,1); emit(EV_SYN,SYN_REPORT,0);
    usleep(300000);
    press(BTN_LEFT);
    if(hold) {
        alarm(35);
        puts("MOUSE_RELEASED"); fflush(stdout);
        char line[16];
        if(!fgets(line,sizeof line,stdin) || strcmp(line,"detach\n")) return 3;
    }
    check(ioctl(fd,UI_DEV_DESTROY)==0,"destroy");
    close(fd);
    return 0;
}
