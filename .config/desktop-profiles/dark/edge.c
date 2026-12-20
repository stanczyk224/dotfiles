#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <cairo-xlib.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { height = 24 };
static Display *d;
static Window root, sensor, bar;
static int width, visible, fd = -1;
static Atom count, current, names;
static char status[128] = "net --    vol --";

static unsigned long cardinal(Atom a) {
    Atom type;
    int format;
    unsigned long n, more, value = 0;
    unsigned char *data = NULL;
    if (XGetWindowProperty(d,root,a,0,1,False,XA_CARDINAL,&type,&format,
                           &n,&more,&data)==Success && format==32 && n)
        value = *(unsigned long *)data;
    if (data) XFree(data);
    return value;
}

static void draw(void) {
    if (!visible) return;
    cairo_surface_t *s = cairo_xlib_surface_create(d,bar,DefaultVisual(d,DefaultScreen(d)),width,height);
    cairo_t *c = cairo_create(s);
    cairo_push_group(c);
    cairo_set_source_rgb(c,0,0,0);
    cairo_paint(c);
    cairo_select_font_face(c,"monospace",CAIRO_FONT_SLANT_NORMAL,CAIRO_FONT_WEIGHT_NORMAL);
    cairo_set_font_size(c,12);
    unsigned long active=cardinal(current), total=cardinal(count);
    Atom type;
    int fmt;
    unsigned long n=0, more;
    unsigned char *data=NULL;
    XGetWindowProperty(d,root,names,0,4096,
                       False,AnyPropertyType,&type,&fmt,&n,&more,&data);
    char buf[192], clocktext[16];
    size_t pos=0;
    for (unsigned long i=0; i<total && i<32; i++) {
        long number=0;
        if (fmt==8 && pos<n) {
            char *name=(char *)data+pos;
            number=strtol(name,NULL,10);
            pos+=strlen(name)+1;
        }
        snprintf(buf,sizeof buf,"%ld",number>0?number:(long)i+1);
        double g=i==active?.82:.47;
        cairo_set_source_rgb(c,g,g,g);
        cairo_move_to(c,12+i*27,16);
        cairo_show_text(c,buf);
    }
    if (data) XFree(data);
    time_t now=time(NULL);
    strftime(clocktext,sizeof clocktext,"%H:%M",localtime(&now));
    snprintf(buf,sizeof buf,"%s    %s",status,clocktext);
    cairo_text_extents_t ext;
    cairo_text_extents(c,buf,&ext);
    cairo_move_to(c,width-ext.x_advance-12,16);
    cairo_set_source_rgb(c,.63,.63,.63);
    cairo_show_text(c,buf);
    cairo_pop_group_to_source(c);
    cairo_paint(c);
    cairo_destroy(c);
    cairo_surface_destroy(s);
}

// Run status queries off the event loop so a slow audio server cannot delay hiding.
static void refresh(void) {
    int p[2];
    if (fd>=0 || pipe(p)) return;
    pid_t pid=fork();
    if (!pid) {
        signal(SIGCHLD,SIG_DFL);
        close(p[0]);
        dup2(p[1],1);
        close(p[1]);
        close(ConnectionNumber(d));
        execl("/bin/sh","sh","-c",
            "net=$(ip route show default | awk 'NR==1 {for(i=1;i<NF;i++) if($i==\"dev\") print $(i+1)}'); "
            "vol=$(LC_ALL=C timeout 1 wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null | "
            "awk '/MUTED/{print \"mute\";next} /Volume/{printf \"%.0f%%\",$2*100}'); "
            "printf 'net %.24s    vol %.10s' \"${net:-offline}\" \"${vol:---}\"", (char *)NULL);
        _exit(1);
    }
    close(p[1]);
    if (pid<0) close(p[0]); else fd=p[0];
}

int main(int argc,char **argv) {
    d=XOpenDisplay(NULL);
    if (!d) return 1;
    root=DefaultRootWindow(d);
    XSetWindowBackground(d,root,BlackPixel(d,DefaultScreen(d)));
    XDeleteProperty(d,root,XInternAtom(d,"_XROOTPMAP_ID",False));
    XDeleteProperty(d,root,XInternAtom(d,"ESETROOT_PMAP_ID",False));
    XClearWindow(d,root);
    if (argc>1 && !strcmp(argv[1],"--black")) { XCloseDisplay(d); return 0; }
    signal(SIGCHLD,SIG_IGN);
    width=DisplayWidth(d,DefaultScreen(d));
    names=XInternAtom(d,"_NET_DESKTOP_NAMES",False);
    count=XInternAtom(d,"_NET_NUMBER_OF_DESKTOPS",False);
    current=XInternAtom(d,"_NET_CURRENT_DESKTOP",False);
    XSetWindowAttributes a={.override_redirect=True,.event_mask=EnterWindowMask};
    sensor=XCreateWindow(d,root,0,0,width,1,0,0,InputOnly,CopyFromParent,
                         CWOverrideRedirect|CWEventMask,&a);
    a.event_mask=LeaveWindowMask|ExposureMask;
    a.background_pixel=BlackPixel(d,DefaultScreen(d));
    bar=XCreateWindow(d,root,0,0,width,height,0,CopyFromParent,InputOutput,CopyFromParent,
                      CWOverrideRedirect|CWEventMask|CWBackPixel,&a);
    XStoreName(d,bar,"Dark status");
    XSelectInput(d,root,StructureNotifyMask|SubstructureNotifyMask|PropertyChangeMask);
    XMapRaised(d,sensor);
    for (;;) {
        while (XPending(d)) {
            XEvent e;
            XNextEvent(d,&e);
            if (e.type==EnterNotify && e.xcrossing.window==sensor && !visible && e.xcrossing.mode!=NotifyGrab) {
                visible=1;
                XMapRaised(d,bar);
                XFlush(d);
                refresh();
                draw();
                // The pointer may have left before MapWindow reached the server.
                Window r,w;
                int x,y,rx,ry;
                unsigned mask;
                if (!XQueryPointer(d,bar,&r,&w,&rx,&ry,&x,&y,&mask) || y<0 || y>=height) {
                    visible=0;
                    XUnmapWindow(d,bar);
                }
            } else if (e.type==LeaveNotify && e.xcrossing.window==bar) {
                visible=0;
                XUnmapWindow(d,bar);
                XRaiseWindow(d,sensor);
                XFlush(d);
            } else if (e.type==ConfigureNotify && e.xconfigure.window==root) {
                width=e.xconfigure.width;
                XResizeWindow(d,sensor,width,1);
                XResizeWindow(d,bar,width,height);
            } else if ((e.type==MapNotify && e.xmap.window!=bar && e.xmap.window!=sensor) ||
                       (e.type==ConfigureNotify && e.xconfigure.window!=bar && e.xconfigure.window!=sensor)) {
                XRaiseWindow(d,visible?bar:sensor);
            } else if (e.type==Expose || (e.type==PropertyNotify &&
                       (e.xproperty.atom==count || e.xproperty.atom==current ||
                        e.xproperty.atom==names))) draw();
        }
        struct pollfd f[]={{ConnectionNumber(d),POLLIN,0},{fd,POLLIN,0}};
        int ready=poll(f,2,visible?2000:-1);
        if (!ready) { refresh(); draw(); }
        if (ready>0 && f[1].revents) {
            ssize_t n=read(fd,status,sizeof status-1);
            if (n>0) status[n]=0;
            close(fd);
            fd=-1;
            draw();
        }
    }
}
