# Run this in Thonny (Run current script) to see what is slow. Takes ~10 seconds.
import time, jpegdec
from presto import Presto
p = Presto(full_res=True)
d = p.display
W, H = d.get_bounds()
def t(label, fn, n=5):
    a = time.ticks_ms()
    for _ in range(n): fn()
    print("%-28s %4d ms" % (label, time.ticks_diff(time.ticks_ms(), a) // n))
j = jpegdec.JPEG(d)
data = open("village_dark.jpg", "rb").read()
def dec():
    j.open_RAM(data); j.decode(0, 0, jpegdec.JPEG_SCALE_FULL, dither=True)
def dec_nd():
    j.open_RAM(data); j.decode(0, 0, jpegdec.JPEG_SCALE_FULL, dither=False)
def clear():
    d.set_pen(d.create_pen(0, 0, 40)); d.clear()
def shapes():
    d.set_pen(d.create_pen(255, 200, 0))
    for i in range(40): d.circle(10 + i * 10, 200, 8)
t("JPEG decode (dither)", dec)
t("JPEG decode (no dither)", dec_nd)
t("clear screen", clear)
t("40 circles", shapes)
t("presto.update()", p.update)
p.touch.poll()
print("Touch the screen corners now; printing x,y for 8 seconds")
end = time.ticks_add(time.ticks_ms(), 8000)
while time.ticks_diff(end, time.ticks_ms()) > 0:
    p.touch.poll()
    if p.touch.state: print("touch", p.touch.x, p.touch.y)
    time.sleep(0.05)
