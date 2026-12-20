import shutil
import time

digits = dict(zip("0123456789:", [
    "75557", "26227", "71747", "71717", "55711", "74717",
    "74757", "71111", "75757", "75717", "02020"
]))
try:
    print("\033[?25l", end="")
    while True:
        w, h = shutil.get_terminal_size()
        now = time.strftime("%H:%M:%S")
        scale = 2 if w >= 57 else 1
        rows = [(" " * scale).join("".join("#" * scale if int(digits[d][i]) & b
                else " " * scale for b in (4, 2, 1)) if d != ":" else
                ("#" if i in (1, 3) else " ") * scale for d in now) for i in range(5)]
        if w < 29 or h < 8:
            rows = [now]
        else:
            rows += ["", time.strftime("%d.%m.%Y")]
        print("\033[H\033[2J\033[38;2;122;162;247m" + "\n" * max(0, (h-len(rows))//2)
              + "\n".join(r.center(w).rstrip() for r in rows), end="", flush=True)
        time.sleep(1-time.time()%1)
except KeyboardInterrupt:
    pass
finally:
    print("\033[0m\033[?25h")
