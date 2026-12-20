/* XEmbed tray manager for the panel's own GtkBox. GTK owns the X connection. */
#include <gtk/gtk.h>
#include <gtk/gtkx.h>
#include <gdk/gdkx.h>
#include <X11/Xatom.h>
static Atom opcode;
static Window owner;
static GdkFilterReturn dock_request(GdkXEvent *raw,GdkEvent *event,gpointer data) {
    XEvent *e=raw;
    if(e->type!=ClientMessage || e->xclient.window!=owner ||
       e->xclient.message_type!=opcode || e->xclient.data.l[1]!=0) return GDK_FILTER_CONTINUE;
    Window id=e->xclient.data.l[2];
    if (!id || id==owner) return GDK_FILTER_REMOVE;
    GtkWidget *slot=gtk_socket_new();
    gtk_widget_set_size_request(slot,24,24);
    gtk_widget_set_halign(slot,GTK_ALIGN_CENTER);
    gtk_widget_set_valign(slot,GTK_ALIGN_CENTER);
    gtk_box_pack_start(GTK_BOX(data),slot,FALSE,TRUE,0);
    gtk_widget_show(slot);
    gtk_socket_add_id(GTK_SOCKET(slot),id);
    return GDK_FILTER_REMOVE;
}
int install_dock(GtkWidget *window,GtkWidget *tray,int height) {
    GdkWindow *g=gtk_widget_get_window(window);
    Display *d=GDK_WINDOW_XDISPLAY(g);
    owner=GDK_WINDOW_XID(g);
    Window root=DefaultRootWindow(d);
    unsigned long strut[12]={0,0,height,0,0,0,0,0,0,DisplayWidth(d,DefaultScreen(d))-1,0,0};
    XChangeProperty(d,owner,XInternAtom(d,"_NET_WM_STRUT",False),XA_CARDINAL,32,PropModeReplace,(unsigned char*)strut,4);
    XChangeProperty(d,owner,XInternAtom(d,"_NET_WM_STRUT_PARTIAL",False),XA_CARDINAL,32,PropModeReplace,(unsigned char*)strut,12);
    char name[64];g_snprintf(name,sizeof name,"_NET_SYSTEM_TRAY_S%d",DefaultScreen(d));
    Atom sel=XInternAtom(d,name,False);
    if(XGetSelectionOwner(d,sel)!=None) return 0;
    opcode=XInternAtom(d,"_NET_SYSTEM_TRAY_OPCODE",False);
    unsigned long horizontal=0,size=22;
    XChangeProperty(d,owner,XInternAtom(d,"_NET_SYSTEM_TRAY_ORIENTATION",False),XA_CARDINAL,32,PropModeReplace,(unsigned char*)&horizontal,1);
    XChangeProperty(d,owner,XInternAtom(d,"_NET_SYSTEM_TRAY_ICON_SIZE",False),XA_CARDINAL,32,PropModeReplace,(unsigned char*)&size,1);
    XSetSelectionOwner(d,sel,owner,CurrentTime);
    if(XGetSelectionOwner(d,sel)!=owner) return 0;
    gdk_window_add_filter(g,dock_request,tray);
    XEvent send={0};
    send.xclient.type=ClientMessage;send.xclient.window=root;
    send.xclient.message_type=XInternAtom(d,"MANAGER",False);send.xclient.format=32;
    send.xclient.data.l[0]=CurrentTime;send.xclient.data.l[1]=sel;send.xclient.data.l[2]=owner;
    XSendEvent(d,root,False,StructureNotifyMask,&send);
    XFlush(d);
    return 1;
}

#include <X11/extensions/shape.h>

/* Set before mapping and again after GTK has installed its window hints.
 * The system Picom rules explicitly skip shadows on _GTK_FRAME_EXTENTS@. */
void grimoire_no_shadow(GtkWidget *widget) {
    GdkWindow *g=gtk_widget_get_window(widget);
    if (!g || !GDK_IS_X11_WINDOW(g)) return;
    gdk_window_set_shadow_width(g,0,0,0,0);
    Display *d=GDK_WINDOW_XDISPLAY(g);
    Window xid=GDK_WINDOW_XID(g);
    unsigned long zero[4]={0,0,0,0};
    XChangeProperty(d,xid,XInternAtom(d,"_GTK_FRAME_EXTENTS",False),XA_CARDINAL,32,
                    PropModeReplace,(unsigned char *)zero,4);
    XChangeProperty(d,xid,XInternAtom(d,"_COMPTON_SHADOW",False),XA_CARDINAL,32,
                    PropModeReplace,(unsigned char *)zero,1);
    XDeleteProperty(d,xid,XInternAtom(d,"_KDE_NET_WM_SHADOW",False));
    XFlush(d);
}

/* Used only by --test-live to check the X server's effective shape. */
int grimoire_shape(unsigned long xid) {
    Display *d=XOpenDisplay(NULL);
    if (!d) return -1;
    int count=0,order=0,event,error;
    if (XShapeQueryExtension(d,&event,&error)) {
        XRectangle *rects=XShapeGetRectangles(d,xid,ShapeBounding,&count,&order);
        if (rects) XFree(rects);
    }
    XCloseDisplay(d);
    return count;
}

/* A desktop window is outside i3's focus tree. Focus only on an explicit
 * editor click, without a keyboard grab or raising the widget above i3. */
void journal_focus(GtkWidget *widget, unsigned long timestamp) {
    GdkWindow *g=gtk_widget_get_window(widget);
    if (!g || !GDK_IS_X11_WINDOW(g) || !gtk_widget_get_mapped(widget)) return;
    GdkDisplay *display=gdk_window_get_display(g);
    Display *d=GDK_WINDOW_XDISPLAY(g);
    gdk_x11_display_error_trap_push(display);
    XSetInputFocus(d,GDK_WINDOW_XID(g),RevertToPointerRoot,timestamp);
    XFlush(d);
    gdk_x11_display_error_trap_pop_ignored(display);
}
