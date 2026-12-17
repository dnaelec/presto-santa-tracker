# Santa's Room Lights - for the Pimoroni Plasma 2350 W and the 10 m LED Star Wire
#
# Save this as main.py on the Plasma 2350 W, with a secrets.py next to it:
#   WIFI_SSID = "your network"
#   WIFI_PASSWORD = "your password"
# (the same secrets.py as the Presto Santa Tracker uses).
#
# The lights run their effects on their own, so they keep going even if the
# Presto is off. The Presto (or a phone browser) changes them over Wi-Fi:
#   http://<plasma's address>/            a simple control page for a phone
#   http://<plasma's address>/api?mode=rainbow&bright=0.4
#   http://<plasma's address>/state       what the lights are doing now
# The Plasma prints its address in Thonny's shell when it joins Wi-Fi.
# The button on the board steps through the effects too.

import time
import math
import random
import json
import machine
import plasma

# =====================================================================
#                              SETTINGS
# =====================================================================
NUM_LEDS = 66              # the 10 m Star Wire has 66 stars
COLOR_ORDER = "BGR"        # Star Wire is BGR. If red shows wrong, try "RGB", "GRB",
                           # "RBG", "GBR" or "BRG" (test with the red dot on the phone page)
MAX_BRIGHTNESS = 0.6       # cap for safety and USB power (66 stars at full white is ~3 A)
START_MODE = "twinkle"     # effect when first switched on (until you choose another)
START_BRIGHTNESS = 0.4     # 0 to 1
FADE_SECONDS = 1.0         # how long the lights take to fade between effects
FPS = 40                   # animation frames per second
HOSTNAME = "santa-lights"
HTTP_PORT = 80
FIND_PORT = 5005           # the Presto finds the lights on this UDP port
# =====================================================================

# Rainbow spiral settings (from last year's tree effect)
SPIRAL_SPEED = 2.0         # how fast the spiral moves along the wire
SPIRAL_TIGHTNESS = 0.5     # how many bright bands there are
SPIRAL_STRETCH = 50.0      # higher = rainbow colours more spread out
SPIRAL_DIM = 0.2           # brightness of the dips between bands (keep above 0)

MODES = ("off", "colour", "twinkle", "rainbow", "spiral", "christmas", "candy",
         "snow", "fire", "santa", "nightlight")
BUTTON_CYCLE = ("twinkle", "rainbow", "spiral", "christmas", "candy", "snow", "fire",
                "santa", "nightlight", "off")

# ---------- LED strip ----------
_order = getattr(plasma, "COLOR_ORDER_" + COLOR_ORDER, plasma.COLOR_ORDER_BGR)
_board = None
for _mod in ("plasma2040", "plasma_stick"):     # Plasma 2350 W, or a Plasma Stick
    try:
        _board = getattr(__import__("plasma", None, None, [_mod]), _mod)
        break
    except (ImportError, AttributeError):
        pass
_DAT = getattr(_board, "DAT", 15)
strip = plasma.WS2812(NUM_LEDS, 0, 0, _DAT, color_order=_order)
strip.start()

# ---------- state (remembered across power cuts) ----------
STATE_FILE = "lights_state.json"
state = {"mode": START_MODE, "r": 255, "g": 180, "b": 90,
         "bright": START_BRIGHTNESS}
try:
    with open(STATE_FILE) as f:
        saved = json.load(f)
    if saved.get("mode") in MODES:
        state.update(saved)
except Exception:
    pass

def save_state():
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(state, f)
    except Exception as e:
        print("Couldn't save state:", e)

def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v

def set_state(mode=None, r=None, g=None, b=None, bright=None):
    """Change what the lights are doing. Returns True if something changed."""
    global fade_from, fade_t0
    new = dict(state)
    if mode in MODES:
        new["mode"] = mode
    if r is not None:
        new["r"], new["g"], new["b"] = (int(clamp(r, 0, 255)), int(clamp(g, 0, 255)),
                                        int(clamp(b, 0, 255)))
        if mode is None:
            new["mode"] = "colour"
    if bright is not None:
        new["bright"] = clamp(float(bright), 0.0, 1.0)
    if new == state:
        return False
    fade_from = [tuple(p) for p in shown]     # crossfade from what's showing now
    fade_t0 = time.ticks_ms()
    state.update(new)
    save_state()
    print("Lights:", state)
    return True

# ---------- effects: each returns (r, g, b) 0-255 for star i at time t (seconds) ----------
PHASE = [random.random() * 6.283 for _ in range(NUM_LEDS)]
SPEED = [0.6 + random.random() * 1.2 for _ in range(NUM_LEDS)]
sparkle = [0.0] * NUM_LEDS

def hsv(h, s, v):
    h = (h % 1.0) * 6
    i = int(h)
    f = h - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = ((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))[i % 6]
    return r * 255, g * 255, b * 255

def effect(mode, i, t):
    if mode == "off":
        return 0, 0, 0
    if mode == "colour":
        return state["r"], state["g"], state["b"]
    if mode == "twinkle":                     # warm white stars, each on its own beat
        v = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * SPEED[i] + PHASE[i])) ** 2
        return 255 * v, 190 * v, 110 * v
    if mode == "rainbow":                     # a slow rainbow drifting along the wire
        return hsv(t * 0.03 + i / NUM_LEDS, 1.0, 1.0)
    if mode == "spiral":                      # rainbow with bright bands spiralling along
        hue = i / SPIRAL_STRETCH + t * 0.1
        wave = math.sin(i * SPIRAL_TIGHTNESS - t * SPIRAL_SPEED)
        return hsv(hue, 1.0, SPIRAL_DIM + (1 - SPIRAL_DIM) * (wave + 1) / 2)
    if mode == "christmas":                   # red, green and gold, gently swapping
        k = (i + int(t / 4)) % 3
        v = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 1.3 + PHASE[i]))
        c = ((230, 20, 20), (20, 200, 40), (255, 170, 30))[k]
        return c[0] * v, c[1] * v, c[2] * v
    if mode == "candy":                       # red and white stripes, creeping along
        x = (i - t * 1.5) / 3.0
        f = 0.5 + 0.5 * math.sin(x * math.pi)
        return 255, 255 * f * f, 255 * f * f
    if mode == "snow":                        # icy blue with white flakes sparkling
        if random.random() < 0.012:
            sparkle[i] = 1.0
        s = sparkle[i]
        return 40 + 215 * s, 80 + 175 * s, 160 + 95 * s
    if mode == "fire":                        # a cosy flickering glow
        v = 0.55 + 0.45 * random.random() ** 3
        return 255 * v, 90 * v * v, 10 * v
    if mode == "santa":                       # golden magic sweeping past
        x = (i / NUM_LEDS - t * 0.12) % 1.0
        head = max(0.0, 1 - x * 8)
        tw = 0.15 + 0.1 * math.sin(t * 3 + PHASE[i])
        v = max(head, tw)
        return 255 * v, 200 * v, 80 * v
    if mode == "nightlight":                  # soft amber, slowly breathing
        v = 0.35 + 0.25 * (0.5 + 0.5 * math.sin(t * 0.6))
        return 255 * v, 120 * v, 40 * v
    return 0, 0, 0

shown = [(0, 0, 0)] * NUM_LEDS
fade_from = None
fade_t0 = time.ticks_ms()
_t0 = time.ticks_ms()

def frame():
    global fade_from
    now = time.ticks_ms()
    t = time.ticks_diff(now, _t0) / 1000
    mode = state["mode"]
    br = clamp(state["bright"], 0, 1) * MAX_BRIGHTNESS
    a = 1.0
    if fade_from is not None:
        a = time.ticks_diff(now, fade_t0) / (FADE_SECONDS * 1000)
        if a >= 1:
            a = 1.0
            fade_from = None
    for i in range(NUM_LEDS):
        if sparkle[i] > 0:
            sparkle[i] = max(0.0, sparkle[i] - 0.03)
        r, g, b = effect(mode, i, t)
        r, g, b = r * br, g * br, b * br
        if fade_from is not None:
            fr, fg, fb = fade_from[i]
            r, g, b = fr + (r - fr) * a, fg + (g - fg) * a, fb + (b - fb) * a
        shown[i] = (r, g, b)
        strip.set_rgb(i, int(r), int(g), int(b))

# ---------- the button on the board steps through the effects ----------
button = None
for _name in ("BUTTON_A", "USER_SW", "BUTTON_B"):
    _pin = getattr(_board, _name, None) if _board else None
    if _pin is not None:
        button = machine.Pin(_pin, machine.Pin.IN, machine.Pin.PULL_UP)
        break
_btn_was = False

def check_button():
    global _btn_was
    if button is None:
        return
    down = button.value() == 0
    if down and not _btn_was:
        cur = state["mode"]
        nxt = BUTTON_CYCLE[(BUTTON_CYCLE.index(cur) + 1) % len(BUTTON_CYCLE)] \
            if cur in BUTTON_CYCLE else BUTTON_CYCLE[0]
        set_state(mode=nxt)
    _btn_was = down

# ---------- Wi-Fi ----------
try:
    import network
except ImportError:
    network = None
wlan = None
my_ip = None

def wifi_start():
    global wlan
    if network is None or socket is None:
        print("This firmware has no Wi-Fi support: the lights will run on their own")
        print("(the board's button still changes the effect). To control them from the")
        print("Presto, install the Plasma 2350 W firmware with Wi-Fi - see the README.")
        return
    try:
        from secrets import WIFI_SSID, WIFI_PASSWORD
    except ImportError:
        print("No secrets.py with WIFI_SSID / WIFI_PASSWORD: running without Wi-Fi")
        return
    try:
        network.hostname(HOSTNAME)
    except Exception:
        pass
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    try:
        wlan.config(pm=0xa11140)          # keep Wi-Fi awake so the lights answer quickly
    except Exception:
        pass
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)

def wifi_ip():
    if wlan is None:
        return None
    try:
        if wlan.isconnected():
            return wlan.ifconfig()[0]
    except Exception:
        pass
    return None

# ---------- web server ----------
try:
    import asyncio
except ImportError:
    import uasyncio as asyncio

def unquote(s):
    s = s.replace("+", " ")
    out = ""
    i = 0
    while i < len(s):
        if s[i] == "%" and i + 2 < len(s) + 1:
            try:
                out += chr(int(s[i + 1:i + 3], 16))
                i += 3
                continue
            except ValueError:
                pass
        out += s[i]
        i += 1
    return out

def parse_query(q):
    args = {}
    for part in q.split("&"):
        if "=" in part:
            k, v = part.split("=", 1)
            args[unquote(k)] = unquote(v)
    return args

def apply_args(args):
    def num(k):
        try:
            return float(args[k]) if k in args else None
        except ValueError:
            return None
    r, g, b = num("r"), num("g"), num("b")
    if "hex" in args and len(args["hex"].lstrip("#")) == 6:
        h = args["hex"].lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    if r is None or g is None or b is None:
        r = g = b = None
    set_state(mode=args.get("mode"), r=r, g=g, b=b, bright=num("bright"))

PAGE = """<!doctype html><html><head><meta name=viewport content="width=device-width,initial-scale=1">
<title>Santa's Room Lights</title><style>
body{font-family:sans-serif;background:#141a46;color:#fff;margin:0;padding:16px;text-align:center}
h1{font-size:22px}button{font-size:17px;margin:5px;padding:14px 10px;width:44%;border:0;border-radius:12px;
background:#3478f6;color:#fff}.sw{width:46px;height:46px;border-radius:50%;padding:0}
input{width:80%}</style></head><body><h1>&#11088; Santa's Room Lights</h1><div id=b></div>
<p><input type=range min=0 max=100 id=br></p><div id=c></div><p id=s></p><script>
const M=[["twinkle","Twinkle"],["rainbow","Rainbow"],["spiral","Rainbow spiral"],["christmas","Christmas"],["candy","Candy cane"],
["snow","Snowfall"],["fire","Cosy fire"],["santa","Magic"],["nightlight","Night light"],["off","Off"]];
const C=["e8343c","ff8c1e","ffc832","34be62","3c96ff","8c50dc","ff78b4","ffbe78"];
function go(q){fetch("/api?"+q).then(r=>r.json()).then(show)}
function show(s){document.getElementById("s").textContent="Now: "+s.mode;
document.getElementById("br").value=Math.round(s.bright*100)}
let b=document.getElementById("b");M.forEach(m=>{let e=document.createElement("button");
e.textContent=m[1];e.onclick=()=>go("mode="+m[0]);b.appendChild(e)});
let c=document.getElementById("c");C.forEach(h=>{let e=document.createElement("button");
e.className="sw";e.style.background="#"+h;e.onclick=()=>go("hex="+h);c.appendChild(e)});
document.getElementById("br").onchange=e=>go("bright="+(e.target.value/100));
fetch("/state").then(r=>r.json()).then(show)</script></body></html>"""

async def handle(reader, writer):
    try:
        line = await reader.readline()
        while True:                       # skip the headers
            h = await reader.readline()
            if not h or h in (b"\r\n", b"\n"):
                break
        parts = line.decode().split(" ")
        path = parts[1] if len(parts) > 1 else "/"
        if "?" in path:
            path, q = path.split("?", 1)
        else:
            q = ""
        if path == "/api":
            apply_args(parse_query(q))
            body, ctype = json.dumps(state), "application/json"
        elif path == "/state":
            body, ctype = json.dumps(state), "application/json"
        elif path == "/":
            body, ctype = PAGE, "text/html"
        else:
            writer.write(b"HTTP/1.0 404 Not Found\r\n\r\n")
            await writer.drain()
            return
        data = body.encode()
        writer.write(("HTTP/1.0 200 OK\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
                      "Access-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n"
                      % (ctype, len(data))).encode())
        writer.write(data)
        await writer.drain()
    except Exception as e:
        print("Request failed:", e)
    finally:
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass

# ---------- "where are the lights?" answers for the Presto ----------
try:
    import socket
except ImportError:
    try:
        import usocket as socket
    except ImportError:
        socket = None
finder = None

def finder_start():
    global finder
    if socket is None:
        return
    try:
        finder = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        finder.bind(("0.0.0.0", FIND_PORT))
        finder.setblocking(False)
    except Exception as e:
        print("Finder not available:", e)
        finder = None

def finder_poll():
    if finder is None:
        return
    try:
        data, addr = finder.recvfrom(64)
    except Exception:
        return
    if data.startswith(b"SANTALIGHTS?"):
        try:
            finder.sendto(b"SANTALIGHTS!", addr)
        except Exception:
            pass

# ---------- main ----------
async def animate():
    period = 1000 // FPS
    while True:
        t = time.ticks_ms()
        frame()
        check_button()
        finder_poll()
        await asyncio.sleep_ms(max(1, period - time.ticks_diff(time.ticks_ms(), t)))

async def network_keeper():
    global my_ip, finder
    server = None
    last_try = time.ticks_ms()
    while True:
        ip = wifi_ip()
        if ip and ip != my_ip:
            my_ip = ip
            print("Santa's Room Lights at http://%s/" % ip)
            if server is None:
                server = await asyncio.start_server(handle, "0.0.0.0", HTTP_PORT)
            if finder is None:
                finder_start()
        elif not ip and wlan is not None and time.ticks_diff(time.ticks_ms(), last_try) > 30000:
            last_try = time.ticks_ms()
            my_ip = None
            try:
                wlan.disconnect()
            except Exception:
                pass
            wifi_start()
        await asyncio.sleep(1)

async def main():
    wifi_start()
    asyncio.create_task(network_keeper())
    await animate()

fade_from = [(0, 0, 0)] * NUM_LEDS  # start with a gentle fade in
fade_t0 = time.ticks_ms()
print("Santa's Room Lights: starting with", state["mode"])
asyncio.run(main())
