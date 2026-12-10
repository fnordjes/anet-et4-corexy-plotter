"""Stream a G-code file to the plotter: one line at a time, wait for Marlin's ok.

Usage: python send.py file.gcode [COM5]   (pyserial: use ../firmware/.venv/Scripts/python)
"""
import sys, time, serial

path = sys.argv[1]; port = sys.argv[2] if len(sys.argv) > 2 else 'COM5'
lines = [l.split(';', 1)[0].strip() for l in open(path)]
lines = [l for l in lines if l]
s = serial.Serial(port, 115200, timeout=1)
time.sleep(2.5)                                    # the board may reset when the port opens
while s.in_waiting: s.readline()
s.write(b'M110 N0\n'); s.flush()
t0 = time.time(); n = len(lines)
def wait_ok(cmd):
    while True:
        r = s.readline().decode(errors='replace').strip()
        if not r: continue
        if r.startswith('ok'): return
        if 'Error' in r or 'error' in r:
            print(f'ERROR after {cmd!r}: {r}', flush=True)
        elif not r.startswith('echo:busy'):
            print(f'  < {r}', flush=True)
wait_ok('M110')
for i, l in enumerate(lines, 1):
    s.write((l + '\n').encode()); s.flush(); wait_ok(l)
    if i % 50 == 0 or i == n:
        print(f'{i}/{n} lines, {time.time() - t0:.0f} s', flush=True)
s.write(b'M400\n'); s.flush(); wait_ok('M400')
print(f'DONE in {time.time() - t0:.0f} s', flush=True)
s.close()
