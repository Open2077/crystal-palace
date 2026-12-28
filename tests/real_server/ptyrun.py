"""ptyrun.py FIFO CMD...: CMD with a terminal for its stdin, fed from FIFO (Open77's console reads a terminal only)."""
import os, select, sys
m, s = os.openpty()
if os.fork() == 0:
    os.close(s)
    os.setsid()
    f = os.open(sys.argv[1], os.O_RDWR)
    ppid = os.getppid()
    while os.getppid() == ppid:
        r, _, _ = select.select([f, m], [], [], 2)
        try:
            if m in r:
                os.read(m, 65536)
            if f in r:
                os.write(m, os.read(f, 4096))
        except OSError:
            break
    os._exit(0)
os.close(m)
os.dup2(s, 0)
os.execv(sys.argv[2], sys.argv[2:])
