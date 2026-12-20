"""Create missing windows and tile only windows owned by this session."""
import json
import os
import subprocess as sp
import sys
import time
from pathlib import Path

app, root = sys.argv[1:]
number, roles = {
    "study": (7, ["notes","browser","terminal"]),
    "stockflow": (8, ["editor","docker","postgres","spring"]),
    "dashboard": (9, ["monitor","earth","audio","clock"]),
    "network": (11, ["bandwidth","connections","totals","latency"]),
    "music": (12, ["player","art","spectrum","lyrics"]),
    "hackerman": (13, ["rain","planet","simulation","digits"])
}[app]
panel = Path(__file__).with_name("panel.sh")

def ipc(*args):
    data = json.loads(sp.check_output(["i3-msg",*args], text=True, timeout=6))
    if isinstance(data, list) and any(not item.get("success",True) for item in data):
        sys.exit("i3 отклонил команду размещения.")
    return data

def windows(node, ws=""):
    if node["type"] == "workspace":
        ws = node["name"]
    if node.get("window"):
        yield node, ws
    for child in node["nodes"] + node["floating_nodes"]:
        yield from windows(child, ws)

def snapshot():
    return list(windows(ipc("-t","get_tree")))

def cls(node):
    return (node.get("window_properties",{}).get("class") or "").lower()

def marked(node, role):
    return "dev-"+role in node["marks"] or cls(node) == "dev-"+role

def sel(n):
    return f'[con_id={n}] '

def focus(n):
    ipc(sel(n)+"focus")

def launch(role, before):
    cwd = root if app == "stockflow" else os.path.expanduser("~")
    if role == "notes":
        cmd = ["obsidian"]
    elif role == "browser":
        cmd = ["firefox","--new-window","about:blank"]
    else:
        cmd = ["kitty","--class","dev-"+role,"--directory",cwd]
        if app in ("dashboard","network","music","hackerman"):
            cmd += ["-o","background=#1a1b26","-o","foreground=#c0caf5","-o","font_size=10"]
        if app in ("music","network","hackerman"):
            cmd += [sys.executable,"-EsB",str(panel.with_name("launch.py")),"panel",role]
        else:
            cmd += [str(panel),role]
    sp.Popen(cmd, start_new_session=True, stdin=sp.DEVNULL, stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    expected = {"notes":"obsidian","browser":"firefox"}.get(role,"dev-"+role)
    for _ in range(125):
        time.sleep(.16)
        for node, _ in snapshot():
            props = node.get("window_properties",{})
            if (node["window"] not in before and cls(node) == expected
                    and not props.get("transient_for") and props.get("window_role") != "pop-up"):
                ipc(sel(node["id"])+"mark --add dev-"+role)
                return node["id"]
    sys.exit("Не удалось дождаться окна " + role)

def main():
    if app == "stockflow" and not os.access(Path(root)/"gradlew", os.X_OK):
        sys.exit("Проверьте путь к проекту и gradlew.")
    items = snapshot()
    ids = {r:n["id"] for r in roles for n,_ in items if marked(n,r)}
    spaces = ipc("-t","get_workspaces")
    occupied = {ws for n,ws in items if n["id"] not in ids.values()}
    reserved = {s["num"] for s in spaces if s["name"] != str(s["num"])}
    candidates = [number,*range(14,1000)]
    existing = [ws for n,ws in items if n["id"] in ids.values()]
    target = next((ws for ws in existing if ws in map(str,candidates) and ws not in occupied),None)
    if not target:
        target = next((str(i) for i in candidates if str(i) not in occupied and i not in reserved),None)
    if not target:
        sys.exit("Нет свободного рабочего пространства.")
    go = "workspace --no-auto-back-and-forth " + target
    ipc(go)
    if len(ids)==len(roles) and set(existing)=={target}:
        return
    for role in roles:
        if role in ids:
            continue
        current = snapshot()
        notes = [n for n,_ in current if cls(n)=="obsidian"]
        if role=="notes" and notes:
            ids[role]=notes[0]["id"]
            ipc(sel(ids[role])+"mark --add dev-notes")
        else:
            ids[role]=launch(role,{n["window"] for n,_ in current})
        ipc(go)
    stage = "dev-stage-"+str(os.getpid())
    for n in ids.values():
        ipc(sel(n)+"move container to workspace "+stage)
    ipc(go)

    def place(index, anchor=None, direction=None):
        if anchor is not None:
            focus(ids[roles[anchor]])
            ipc("split "+direction)
        n = ids[roles[index]]
        ipc(sel(n)+"move container to workspace "+target)
        focus(n)

    place(0)
    if app == "study":
        place(1,0,"h")
        place(2,1,"v")
    else:
        bottom = 3 if app=="stockflow" else 2
        place(bottom,0,"v")
        ipc("resize set height 30 ppt")
        place(1,0,"h")
        ipc("resize set width 40 ppt")
        if app=="stockflow":
            place(2,1,"v")
        else:
            place(3,2,"h")
            ipc("resize set width 40 ppt")
    focus(ids[roles[0]])

try:
    main()
except (OSError, sp.SubprocessError, ValueError):
    sys.exit("Проверьте доступ к i3 IPC и наличие приложений.")
