# Santa Tracker for the Pimoroni Presto (MicroPython)
# Bright, cartoon-style tracker inspired by Google's Santa Tracker.
#
# Save as main.py on the Presto. Wi-Fi details go in secrets.py:
#   WIFI_SSID = "your network"
#   WIFI_PASSWORD = "your password"
#
# Santa's position is SIMULATED from the clock. He starts in Kiribati on
# Christmas Eve (about 12:20 UTC), works his way west around the world, and
# reaches the UK at ARRIVE_UK_HOUR on Christmas morning (default 2am).
#
# Touch controls:
#   bottom button = switch between WORLD MAP and NORTH POLE
#   tap the envelope or yellow ribbon = read Santa's note for the day
#   tap anywhere else = a sparkle burst and a little chime
#
# Optional pictures to copy next to main.py (the painted certificate uses
# certificate.jpg; the others are only used if USE_PAINTED/CALM_PAINTED = True):
#   village_dark.jpg  village_lit.jpg  village_day_dark.jpg  village_day_lit.jpg
#   map_day.jpg  map_night.jpg  certificate.jpg
#
# All the settings are in the SETTINGS block below.

import time
import math
import random
import machine
import json
import socket
from presto import Presto

# =====================================================================
#                              SETTINGS
#  Everything you might want to change is here. Edit, save, restart.
#  Times are hours on a 24-hour clock: 21.5 = 9:30pm, 7.0 = 7am, 0.0 = midnight.
# =====================================================================

# ---- Personal touches ----
NAME = ""      # his name, e.g. "Sam". Leave "" to skip the name messages.
# Santa's note appears on Christmas morning, after Santa has visited.
# Keep each line under about 34 characters. Make it yours!
NOTE_LINES = [
    "Santa has seen how kind you are",
    "and how brave you have been.",
    "You are so loved. Merry Christmas!",
]

# One note from Santa for each of the last 10 days. Tap the envelope on the
# North Pole screen to read it. Write your own! Keep each under about 150
# characters. {name} is replaced with his name (or "my friend" if NAME is empty).
# The number is how many days are left before take-off.
DAILY_NOTES = {
    10: "Ho ho ho, {name}! The workshop lights are on and the elves are so excited.",
    9: "Rudolph says hello! He has been practising his flying just for you.",
    8: "The elves are making toys. Santa thinks about you every single day.",
    7: "Santa heard you are doing your best, {name}. That is always enough.",
    6: "Rudolph has arrived! His nose is extra bright tonight.",
    5: "The sleigh is polished and ready. Santa is so proud of you.",
    4: "Santa is checking the Nice List. Guess whose name is on it, {name}?",
    3: "Today the elves load the sleigh. There is a very special present in there.",
    2: "Almost time! Santa is thinking of you and smiling.",
    1: "Tonight is the night! Close your eyes, {name}, and let the magic happen.",
}

# ---- Where and when Santa visits ----
HOME_NAME = "Birmingham"   # must be one of the cities in ROUTE (further down)
ARRIVE_UK_HOUR = 2.0       # local time Santa reaches home on Christmas morning
UTC_OFFSET_H = 0           # UK winter = 0 (1 during British Summer Time)

# ---- Day and night ----
DAY_FROM = 7.5             # daytime sky (sun, clouds) from this time...
DAY_TO = 16.0              # ...until this time. Night sky (moon, stars) otherwise.
DIM_FROM = 18.5            # screen dims and sounds go quiet from this time
NIGHT_START = 21.5         # bedtime: screen goes OFF from this time...
NIGHT_END = 7.0            # ...until this time (Christmas morning greets him!)
WAKE_SECONDS = 20          # at night, a tap lights the screen for this long

# ---- Screen saving ----
DAY_SLEEP = True           # screen turns off when nobody has touched it...
DAY_SLEEP_MINUTES = 30     # ...for this many minutes. A tap wakes it again.
QUIET_SECONDS = 0          # >0: picture holds still after this many seconds
QUIET_REDRAW = 10          #     untouched, refreshing every this many seconds

# ---- Rear lights ----
LIGHT_LEVEL = 0.55         # brightness, 0 to 1
LIGHTS_WHEN_DARK = True    # lights only on when it's dark outside
NIGHT_LIGHT = True         # soft glowing night light at bedtime...
NIGHT_LIGHT_UNTIL = 0.0    # ...fading out at this time
NIGHT_LIGHT_LEVEL = 0.12   # night light brightness (low steps can look jerky)
NIGHT_NOSE_GLOW = True     # faint red "Rudolph's nose" glow while Santa visits
NIGHT_GLOW_LEVEL = 0.10

# ---- What's on screen ----
DEMO_BUTTON = False        # True = DEMO button (whole trip in DEMO_SECONDS)
DEMO_SECONDS = 90
STAR_GAME = False          # True = catch falling stars on the North Pole screen
MAGIC_GOAL = 10            # stars to catch before the reindeer fly past
VISITORS = True            # an elf or Santa pops out of the workshop now and then
VISIT_GAP = (20, 45)       # seconds between visits (shortest, longest)
RIBBON_SECONDS = 8         # how long each message stays in the yellow ribbon
SNOW_FLAKES = 30           # fewer = a little quicker

# ---- Speed ----
HALF_RES = True            # draw 240x240 and double it up: 2-3x faster
USE_PAINTED = False        # painted JPEG scenery: pretty but ~2 fps on a Presto
CALM_PAINTED = False       # painted picture in the night-time peek (slow)
DITHER = False             # smoother JPEGs, slower decoding
SHOW_FPS = False           # show frames per second under the title bar

# ---- Room lights (optional Pimoroni Plasma 2350 W, see plasma/main.py) ----
ROOM_LIGHTS = True         # LIGHTS button to control the room lights
ROOM_LIGHTS_IP = ""        # blank = find them automatically, or e.g. "192.168.1.50"
ROOM_LIGHTS_BEDTIME = True # room lights go to night light at NIGHT_START and
                           # switch off at NIGHT_LIGHT_UNTIL

# ---- Night-time overrides ----
NIGHT_BUTTONS = True       # WORLD MAP and LIGHTS buttons work in the night peek
NIGHT_SOUNDS = False       # True = chimes still play in the evening and at night
NIGHT_SCREEN_LEVEL = 0.15  # screen brightness for the night peek (0 to 1)

# ---- On-screen settings page ----
SETTINGS_PAGE = True       # tap the title bar 10 times quickly to open it
SETTINGS_TAPS = 10         # how many quick taps on the title bar open it
# Changes made on the settings page are saved in settings.json on the Presto
# and win over the values above. RESET on that page goes back to these.

# ---- Sound ----
SOUND_ON = True            # False = no sounds at all
PIEZO_DUTY = 32768         # speaker volume, 0 (silent) to 32768 (loudest)
# =====================================================================

# Settings that can be changed on the Presto's own settings page:
# (name, label, kind, lowest, highest, step). Times wrap round the clock.
SETTINGS_ITEMS = (
    ("NIGHT_START", "Bedtime", "time", 0, 0, 0.25),
    ("NIGHT_END", "Wake up", "time", 0, 0, 0.25),
    ("DIM_FROM", "Evening dim", "time", 0, 0, 0.25),
    ("DAY_SLEEP_MINUTES", "Screen off (mins)", "num", 0, 120, 5),
    ("SOUND_ON", "Sounds", "bool", 0, 0, 0),
    ("NIGHT_SOUNDS", "Sounds at night", "bool", 0, 0, 0),
    ("NIGHT_BUTTONS", "Buttons at night", "bool", 0, 0, 0),
    ("WAKE_SECONDS", "Night peek (secs)", "num", 10, 120, 10),
    ("LIGHT_LEVEL", "Rear lights", "pct", 0.1, 1.0, 0.05),
    ("LIGHTS_WHEN_DARK", "Lights after dark", "bool", 0, 0, 0),
    ("NIGHT_LIGHT", "Night light", "bool", 0, 0, 0),
    ("NIGHT_LIGHT_LEVEL", "Night light level", "pct", 0.04, 0.4, 0.02),
    ("NIGHT_LIGHT_UNTIL", "Night light until", "time", 0, 0, 0.25),
    ("ROOM_LIGHTS_BEDTIME", "Room lights at bed", "bool", 0, 0, 0),
    ("VISITORS", "Workshop visitors", "bool", 0, 0, 0),
    ("STAR_GAME", "Star game", "bool", 0, 0, 0),
)
SETTINGS_FILE = "settings.json"
SETTINGS_DEFAULTS = {k[0]: globals()[k[0]] for k in SETTINGS_ITEMS}

def load_settings():
    try:
        with open(SETTINGS_FILE) as f:
            saved = json.load(f)
    except Exception:
        return
    for name, v in saved.items():
        if name in SETTINGS_DEFAULTS and type(v) in (int, float, bool):
            globals()[name] = v
    print("Loaded settings from", SETTINGS_FILE)

def save_settings():
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump({k[0]: globals()[k[0]] for k in SETTINGS_ITEMS}, f)
    except Exception as e:
        print("Couldn't save settings:", e)

load_settings()

presto = Presto(full_res=not HALF_RES, ambient_light=False)  # we drive the rear lights ourselves
display = presto.display
W, H = display.get_bounds()
S = W // 240                            # layout is designed on a 240 grid
display.set_font("bitmap8")


def u(n):
    return int(n * S)

# ---------- Wi-Fi + time ----------
synced = False
net_ok = False
try:
    presto.connect()
    net_ok = True
    import ntptime
    ntptime.settime()
    synced = True
except Exception as e:
    print("Network/time setup failed:", e)

# ---------- Colours ----------
def pen(r, g, b):
    return display.create_pen(r, g, b)

WHITE = pen(255, 255, 255)
RED = pen(232, 52, 64)
BLUE = pen(52, 120, 246)
YELLOW = pen(255, 205, 50)
GREEN = pen(52, 190, 98)
PINK = pen(255, 120, 160)
PURPLE = pen(150, 100, 225)
ORANGE = pen(255, 160, 50)
NAVY = pen(38, 44, 140)
INK = pen(50, 30, 90)
OCEAN = pen(80, 180, 245)
BROWN = pen(140, 90, 50)
SKIN = pen(255, 205, 170)
SHADOW = pen(30, 30, 100)
WINDOW = pen(255, 236, 130)
FIR = pen(30, 150, 80)
FIR2 = pen(20, 120, 70)
SNOW = pen(240, 248, 255)
GLOW = pen(255, 240, 150)

# Drawn sky colours, top to bottom: bright blue by day, deep navy at night.
SKY_DAY = []
SKY_NIGHT = []
for i in range(16):
    f = i / 15
    SKY_DAY.append(pen(int(70 + 120 * f), int(150 + 80 * f), int(230 + 22 * f)))
    SKY_NIGHT.append(pen(int(10 + 40 * f), int(14 + 50 * f), int(55 + 95 * f)))
SKY = SKY_NIGHT
SNOW_NIGHT = pen(196, 210, 242)      # moonlit snow
SUN = pen(255, 214, 70)
SUN_GLOW = pen(255, 236, 150)
CLOUD = pen(255, 255, 255)
CLOUD_SHADE = pen(220, 232, 248)
MOON = pen(246, 242, 214)
MOON_GLOW = pen(70, 82, 160)
MOON_SHADE = pen(222, 216, 186)

# ---------- Text helpers ----------
# Text sizes are written for the full 480 screen. At half resolution each size
# is halved (rounding up) so words still fit in their boxes.
def ts(sc):
    return sc if S >= 2 else max(1, (sc * S + 1) // 2)

def th(sc):
    """Height of a line of text at this size."""
    return 8 * ts(sc)

def tw(s, sc):
    try:
        return display.measure_text(s, ts(sc))
    except Exception:
        return len(s) * 6 * ts(sc)

def text(s, x, y, sc, col, shadow=None):
    sc = ts(sc)
    if shadow is not None:
        display.set_pen(shadow)
        display.text(s, x + S, y + S, 1000, sc)
    display.set_pen(col)
    display.text(s, x, y, 1000, sc)

def ctext(s, cx, y, sc, col, shadow=None):
    text(s, cx - tw(s, sc) // 2, y, sc, col, shadow)

def fit(s, maxw, sc):
    while sc > 1 and tw(s, sc) > maxw:
        sc -= 1
    return sc

# ---------- Shape helpers ----------
def rrect(x, y, w, h, r, col):
    display.set_pen(col)
    display.rectangle(x + r, y, w - 2 * r, h)
    display.rectangle(x, y + r, w, h - 2 * r)
    for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                   (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
        display.circle(cx, cy, r)

def draw_sky():
    band = H // 16
    for i, p in enumerate(SKY_DAY if is_day else SKY_NIGHT):
        display.set_pen(p)
        display.rectangle(0, i * band, W, band + 1)

def draw_header(title):
    hb = u(24)
    sh = hb // 2
    step = u(12)
    display.set_pen(WHITE)
    display.rectangle(0, 0, W, hb)
    display.set_pen(RED)
    x = 0
    while x < W + sh:
        display.polygon([(x, 0), (x + step, 0), (x + step - sh, hb), (x - sh, hb)])
        x += step * 2
    sc = 4
    w = tw(title, sc) + u(16)
    rrect(W // 2 - w // 2, u(2), w, hb - u(4), u(6), NAVY)
    ctext(title, W // 2, u(6), sc, WHITE)

def draw_button(x, y, w, h, label, col, sc=None):
    rrect(x, y + S * 2, w, h, u(6), SHADOW)
    rrect(x, y, w, h, u(6), col)
    if sc is None:
        sc = fit(label, w - u(8), 3)
    ctext(label, x + w // 2, y + (h - th(sc)) // 2 + 1, sc, WHITE)

def draw_buttons(demo, page):
    y = u(214)
    bw = u(108)
    if DEMO_BUTTON and ROOM_LIGHTS:
        draw_button(u(8), y, u(70), u(20), "DEMO ON" if demo else "DEMO", ORANGE if demo else RED)
        draw_button(u(84), y, u(72), u(20), "MAP" if page == 1 else "N. POLE", BLUE)
        draw_button(u(162), y, u(70), u(20), "LIGHTS", PURPLE)
    elif DEMO_BUTTON:
        draw_button(u(8), y, bw, u(20), "DEMO ON" if demo else "DEMO", ORANGE if demo else RED)
        draw_button(W - u(8) - bw, y, bw, u(20), "MAP" if page == 1 else "N. POLE", BLUE)
    elif ROOM_LIGHTS:
        draw_button(u(8), y, u(164), u(20), "WORLD MAP" if page == 1 else "NORTH POLE", BLUE)
        draw_button(u(178), y, u(54), u(20), "LIGHTS", PURPLE)
    else:   # no demo button: one wide button across the screen
        draw_button(u(8), y, W - u(16), u(20), "WORLD MAP" if page == 1 else "NORTH POLE", BLUE)

def draw_card(y, label, col):
    rrect(u(8), y + S * 2, u(224), u(28), u(8), SHADOW)
    rrect(u(8), y, u(224), u(28), u(8), col)
    sc = fit(label, u(212), 3)
    ctext(label, W // 2, y + (u(28) - th(sc)) // 2 + 1, sc, INK)

# ---------- Snow ----------
FLAKES = [[random.randint(0, W), random.randint(0, H), random.randint(1, 3)]
          for _ in range(SNOW_FLAKES)]

def draw_snow():
    poll_touch()
    display.set_pen(WHITE)
    for f in FLAKES:
        f[1] += f[2] * S // 2 + 1
        f[0] += random.randint(-1, 1)
        if f[1] > H:
            f[1] = -4
            f[0] = random.randint(0, W)
        display.rectangle(f[0], f[1], S + 1, S + 1)

# ---------- Map data ----------
MX, MY = u(10), u(34)
MW = W - u(20)
MH = MW // 2

def proj(lon, lat):
    return (MX + int((lon + 180) / 360 * MW), MY + int((90 - lat) / 180 * MH))

# Coarse continent outlines (lon, lat) paired with a bright colour
LANDMASSES = [
    (GREEN, [(-168,66),(-140,70),(-95,72),(-80,68),(-62,58),(-55,47),(-70,42),
             (-76,35),(-81,25),(-90,29),(-97,26),(-97,20),(-88,16),(-83,10),
             (-78,8),(-86,12),(-95,16),(-105,20),(-110,24),(-115,30),(-118,34),
             (-124,40),(-125,49),(-135,58),(-150,60),(-165,55)]),
    (ORANGE, [(-78,8),(-60,10),(-50,0),(-35,-7),(-40,-22),(-58,-38),(-65,-45),
              (-68,-55),(-75,-48),(-72,-30),(-81,-5)]),
    (PINK, [(-10,36),(-9,43),(-2,48),(5,52),(10,57),(20,60),(30,70),(60,70),
            (100,77),(140,72),(170,68),(180,65),(160,58),(140,52),(135,43),
            (122,38),(122,30),(110,20),(105,10),(100,2),(98,15),(92,22),(80,15),
            (73,20),(68,24),(57,25),(50,30),(35,36),(28,41),(24,38),(18,40),
            (12,44),(3,43)]),
    (YELLOW, [(-17,21),(-6,36),(10,37),(32,31),(43,12),(51,12),(40,-5),(40,-15),
              (33,-26),(20,-35),(12,-18),(9,-1),(-8,4),(-17,14)]),
    (ORANGE, [(35,30),(48,30),(56,25),(59,22),(52,16),(43,13),(35,28)]),
    (PURPLE, [(114,-22),(130,-12),(142,-11),(153,-26),(147,-38),(135,-35),(115,-34)]),
    (SNOW, [(-55,60),(-20,70),(-20,82),(-60,82),(-72,78)]),
    (GREEN, [(-5,50),(1,51),(0,54),(-3,58),(-6,56)]),
    (YELLOW, [(130,33),(135,35),(141,40),(142,43),(140,36)]),
    (GREEN, [(172,-35),(178,-38),(174,-41),(167,-46),(171,-42)]),
]
POLYS = [(c, [proj(lo, la) for lo, la in poly]) for c, poly in LANDMASSES]

# (name, unwrapped longitude, latitude); arrival hour after 00:00 UTC 24 Dec
# is (360 - lon) / 15.
ROUTE = [
    ("Kiritimati", 202.6, 1.9), ("Auckland", 174.8, -36.8),
    ("Sydney", 151.2, -33.9), ("Tokyo", 139.7, 35.7), ("Seoul", 127.0, 37.6),
    ("Beijing", 116.4, 39.9), ("Bangkok", 100.5, 13.8), ("Delhi", 77.2, 28.6),
    ("Dubai", 55.3, 25.2), ("Moscow", 37.6, 55.8), ("Cairo", 31.2, 30.0),
    ("Rome", 12.5, 41.9), ("Paris", 2.35, 48.9), ("Birmingham", -1.9, 52.5),
    ("Rio", -43.2, -22.9), ("New York", -74.0, 40.7),
    ("Mexico City", -99.1, 19.4), ("Los Angeles", -118.2, 34.0),
    ("Honolulu", -157.9, 21.3),
]
HOME_IDX = [r[0] for r in ROUTE].index(HOME_NAME)
# Delay the whole trip so Santa reaches HOME_NAME at ARRIVE_UK_HOUR
DELAY_H = (24 + ARRIVE_UK_HOUR) - (360 - ROUTE[HOME_IDX][1]) / 15
HOURS = [(360 - lon) / 15 + DELAY_H for _, lon, _ in ROUTE]
START_H, END_H = HOURS[0], HOURS[-1]
HOME_H = HOURS[HOME_IDX]
CITY_XY = [proj(((lon + 180) % 360) - 180, lat) for _, lon, lat in ROUTE]

def wrap_lon(l):
    return ((l + 180) % 360) - 180

def santa_at(h):
    h = max(START_H, min(END_H, h))
    for i in range(len(ROUTE) - 1):
        if HOURS[i] <= h <= HOURS[i + 1]:
            f = (h - HOURS[i]) / (HOURS[i + 1] - HOURS[i])
            lon = ROUTE[i][1] + (ROUTE[i + 1][1] - ROUTE[i][1]) * f
            lat = ROUTE[i][2] + (ROUTE[i + 1][2] - ROUTE[i][2]) * f
            return wrap_lon(lon), lat, i
    return wrap_lon(ROUTE[-1][1]), ROUTE[-1][2], len(ROUTE) - 1

# Pre-computed trail points (hour, x, y) every 15 minutes
TRAIL = []
_t = START_H
while _t <= END_H:
    _lo, _la, _ = santa_at(_t)
    _x, _y = proj(_lo, _la)
    TRAIL.append((_t, _x, _y))
    _t += 0.25
TRAIL_COLS = [RED, YELLOW, GREEN, WHITE, PINK, BLUE]

# ---------- Time helpers ----------
def trip_base():
    now = time.time()
    yr = time.gmtime(now)[0]
    base = time.mktime((yr, 12, 24, 0, 0, 0, 0, 0))
    if now - base > 48 * 3600:
        base = time.mktime((yr + 1, 12, 24, 0, 0, 0, 0, 0))
    return base

def fmt_dur(seconds):
    seconds = int(max(0, seconds))
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m = rem // 60
    if d:
        return "%dd %02dh %02dm" % (d, h, m)
    return "%dh %02dm" % (h, m)

def commas(n):
    s = str(int(n))
    out = ""
    while len(s) > 3:
        out = "," + s[-3:] + out
        s = s[:-3]
    return s + out

def sleeps_to_go(hv):
    """How many sleeps until Christmas morning (children count sleeps, not days)."""
    return max(1, int(-((hv - 24) // 24)))

def status(h):
    if h < START_H:
        sl = sleeps_to_go(h)
        if sl >= 2:
            return "TAKE-OFF IN", "%d SLEEPS" % sl
        return "TAKE-OFF TONIGHT IN", fmt_dur((START_H - h) * 3600)
    if h < HOME_H:
        return "ARRIVES IN UK", fmt_dur((HOME_H - h) * 3600)
    if h <= END_H + 0.5:
        return "DELIVERED TO UK!", "Merry Christmas!"
    return "SANTA IS HOME", "Merry Christmas!"

# ---------- Map screen ----------
def draw_gift(x, y, col):
    g = S * 2
    display.set_pen(col)
    display.rectangle(x - g, y - g, g * 2, g * 2)
    display.set_pen(WHITE)
    display.rectangle(x - 1, y - g, 2, g * 2)
    display.rectangle(x - g, y - 1, g * 2, 2)

def draw_sleigh(x, y, tick):
    y += int(math.sin(tick / 200) * S * 1.5)
    display.set_pen(GLOW)
    display.circle(x, y, u(10))
    # reindeer (travelling west, so it leads on the left)
    display.set_pen(BROWN)
    display.circle(x - u(10), y, u(3))
    display.rectangle(x - u(11), y, S, u(3))
    display.set_pen(RED)
    display.circle(x - u(13), y, S + 1)
    # harness
    display.set_pen(YELLOW)
    display.line(x - u(8), y, x - u(2), y)
    # sleigh
    display.set_pen(RED)
    display.rectangle(x - u(2), y - u(2), u(9), u(4))
    display.circle(x + u(7), y - u(1), u(2))
    display.set_pen(YELLOW)
    display.line(x - u(3), y + u(3), x + u(8), y + u(3))
    # Santa
    display.set_pen(SKIN)
    display.circle(x + u(2), y - u(4), u(2))
    display.set_pen(RED)
    display.polygon([(x, y - u(5)), (x + u(5), y - u(5)), (x + u(4), y - u(9))])
    display.set_pen(WHITE)
    display.circle(x + u(4), y - u(9), S)

def draw_map_screen(h, tick, calm=False):
    painted = False
    if HAVE_JPEG and (USE_PAINTED or (calm and CALM_PAINTED)):
        _bg = map_bg_name()
        ensure_bg(_bg)
        if BG.get(_bg) is None and is_day:       # day picture missing? use night
            _bg = "map_night"
            ensure_bg(_bg)
        painted = draw_painted(_bg)
    if not painted:
        draw_sky()
    if not calm:
        draw_header("SANTA TRACKER")
    if not painted:
        # simple drawn map (used if the JPEGs are missing)
        rrect(MX - u(4), MY - u(4), MW + u(8), MH + u(8), u(8), WHITE)
        rrect(MX, MY, MW, MH, u(5), OCEAN)
        for col, poly in POLYS:
            display.set_pen(col)
            display.polygon(poly)

    in_flight = START_H <= h <= END_H
    # cities: gifts where Santa has been, white dots where he's still to come
    for i, (x, y) in enumerate(CITY_XY):
        if HOURS[i] <= h:
            draw_gift(x, y, TRAIL_COLS[i % len(TRAIL_COLS)])
        else:
            display.set_pen(WHITE)
            display.rectangle(x - 1, y - 1, S + 1, S + 1)
    # sparkle trail
    for k, (t, x, y) in enumerate(TRAIL):
        if t > h:
            break
        display.set_pen(TRAIL_COLS[k % len(TRAIL_COLS)])
        display.rectangle(x, y, S + 1, S + 1)

    if h < START_H:
        sx, sy = proj(0, 80)
        draw_sleigh(sx, sy, tick)
    elif h > END_H:
        sx, sy = proj(-170, 21)
        draw_sleigh(sx, sy, tick)
    else:
        lon, lat, _ = santa_at(h)
        sx, sy = proj(lon, lat)
        draw_sleigh(sx, sy, tick)

    # presents counter on the map (not in the calm night-time peek)
    if in_flight and not calm:
        frac = (h - START_H) / (END_H - START_H)
        s = "Presents: " + commas(frac * 2100000000)
        text(s, MX + u(4), MY + MH - u(9), 2, WHITE, SHADOW)

    # info cards
    label, value = status(h)
    if in_flight:
        _, _, i = santa_at(h)
        draw_card(u(150), "NEAR: " + ROUTE[i][0], YELLOW)
    elif h < START_H:
        draw_card(u(150), "AT THE NORTH POLE", YELLOW)
    else:
        draw_card(u(150), "SANTA IS HOME", YELLOW)
    draw_card(u(182), label + " " + value, GREEN)

# ---------- Painted backgrounds (JPEG files copied next to main.py) ----------
HAVE_JPEG = False
jpeg = None
BG = {}
if True:                # always load it: the certificate uses a painted picture
    try:
        import jpegdec
        jpeg = jpegdec.JPEG(display)
        HAVE_JPEG = True
    except Exception as e:
        print("No jpegdec:", e)

def load_bg(name):
    """Read a JPEG into memory once so it is quick to draw every frame."""
    try:
        with open(name + ".jpg", "rb") as f:
            BG[name] = f.read()
    except Exception as e:
        print("Missing", name, e)
        BG[name] = None

is_day = False          # updated every frame by the main loop

def bg_name(workshop_lit):
    """Pick the right painting: day or night, workshop dark or lit."""
    return "village_" + ("day_" if is_day else "") + ("lit" if workshop_lit else "dark")

BG_ORDER = []           # least recently loaded first

def ensure_bg(name):
    """Load a painting on first use. At most 3 stay in memory."""
    if name not in BG:
        while len(BG_ORDER) >= 3:
            old = BG_ORDER.pop(0)
            if old in BG:
                del BG[old]
        load_bg(name)
        BG_ORDER.append(name)

def map_bg_name():
    return "map_day" if is_day else "map_night"

def draw_painted(name):
    """Draw a painted background. Returns False if it isn't available."""
    data = BG.get(name)
    if not HAVE_JPEG or not data:
        return False
    try:
        jpeg.open_RAM(data)
        jpeg.decode(0, 0, jpegdec.JPEG_SCALE_FULL if S >= 2 else jpegdec.JPEG_SCALE_HALF,
                    dither=DITHER)
        poll_touch()
        return True
    except Exception as e:
        print("JPEG draw failed:", e)
        BG[name] = None
        return False

def draw_smoke(x, b, tick):
    w, hh = u(60), u(40)
    display.set_pen(SMOKE_DAY if is_day else SMOKE)
    for i in range(3):
        rise = ((tick // 40) + i * u(8)) % u(26)
        px = x + w - u(15) + int(math.sin((tick + i * 300) / 400) * u(3))
        display.circle(px, b - hh - u(28) - rise, u(2) + i * S)

# ---------- North Pole screen (builds up over the last 10 days) ----------
# "ds" = days left, counting today as 1. Things appear as ds drops from 10:
#  10 workshop lights + smoke   9 first elf       8 toys pile up
#   7 second elf                6 Rudolph arrives 5 sleigh + third elf
#   4+ more reindeer            3 sleigh is loaded
#   1 Santa checks his list     take-off: sleigh flies away, elves cheer
CAPTIONS = {
    10: "Workshop lights on!", 9: "Elves start making toys",
    8: "Toys are piling up", 7: "More elves join in",
    6: "Rudolph has arrived!", 5: "The sleigh is ready",
    4: "More reindeer arrive", 3: "Loading the sleigh",
    2: "Almost time!", 1: "Santa checks his list!",
}
STARS = ((30, 108), (70, 114), (110, 106), (150, 112),
         (200, 108), (225, 116), (50, 122), (180, 124))
SMOKE = pen(235, 240, 255)
SMOKE_DAY = pen(150, 160, 185)
DARK = pen(60, 70, 120)
BLACK = pen(30, 30, 40)
ELF_COLS = (RED, YELLOW, GREEN, WHITE, PINK, BLUE)

def gift_k(x, y, col, k=1.5):
    g = int(S * 2 * k)
    display.set_pen(col)
    display.rectangle(x - g, y - g, g * 2, g * 2)
    display.set_pen(WHITE)
    display.rectangle(x - 1, y - g, 2, g * 2)
    display.rectangle(x - g, y - 1, g * 2, 2)

def draw_elf(x, b, tick, k, jump):
    y = b - int(abs(math.sin(tick / 180 + k)) * u(jump))
    display.set_pen(INK)
    display.rectangle(x - u(2), y - u(2), u(4), u(2))
    display.set_pen(GREEN)
    display.rectangle(x - u(3), y - u(9), u(6), u(7))
    display.set_pen(SKIN)
    display.circle(x, y - u(11), u(3))
    display.set_pen(RED)
    display.polygon([(x - u(3), y - u(12)), (x + u(3), y - u(12)), (x, y - u(19))])
    display.set_pen(WHITE)
    display.circle(x, y - u(19), S)

def draw_deer(x, b, rudolph, tick):
    display.set_pen(BROWN)
    display.rectangle(x - u(5), b - u(9), u(9), u(5))
    display.rectangle(x - u(4), b - u(4), S, u(4))
    display.rectangle(x + u(2), b - u(4), S, u(4))
    display.circle(x - u(6), b - u(11), u(3))
    display.line(x - u(8), b - u(14), x - u(10), b - u(18))
    display.line(x - u(5), b - u(14), x - u(4), b - u(18))
    if rudolph and (tick // 300) % 2:
        display.set_pen(RED)
        display.circle(x - u(9), b - u(11), S + 1)
    else:
        display.set_pen(INK)
        display.circle(x - u(9), b - u(11), S)

def draw_santa_standing(x, b, tick):
    wave = int(math.sin(tick / 120) * u(2))
    display.set_pen(BLACK)
    display.rectangle(x - u(4), b - u(3), u(3), u(3))
    display.rectangle(x + u(1), b - u(3), u(3), u(3))
    display.set_pen(RED)
    display.rectangle(x - u(4), b - u(16), u(8), u(13))
    display.set_pen(BLACK)
    display.rectangle(x - u(4), b - u(9), u(8), S)
    display.set_pen(RED)
    display.line(x + u(4), b - u(14), x + u(8), b - u(19) + wave)
    display.set_pen(SKIN)
    display.circle(x, b - u(19), u(3))
    display.set_pen(WHITE)
    display.circle(x, b - u(16), u(3))
    display.set_pen(RED)
    display.polygon([(x - u(3), b - u(21)), (x + u(3), b - u(21)), (x + u(2), b - u(27))])
    display.set_pen(WHITE)
    display.circle(x + u(2), b - u(27), S)

def draw_sleigh_v(x, y, k, santa, loaded):
    def q(n):
        return int(n * S * k)
    display.set_pen(RED)
    display.rectangle(x - q(8), y - q(2), q(16), q(5))
    display.circle(x + q(8), y - q(1), q(3))
    display.set_pen(YELLOW)
    display.line(x - q(10), y + q(5), x + q(11), y + q(5))
    display.line(x - q(10), y + q(5), x - q(12), y + q(2))
    if loaded:
        gift_k(x - q(4), y - q(5), BLUE, 1.0)
        gift_k(x + q(2), y - q(6), GREEN, 1.2)
        gift_k(x + q(7), y - q(5), PINK, 1.0)
    if santa:
        display.set_pen(SKIN)
        display.circle(x - q(1), y - q(5), q(2))
        display.set_pen(RED)
        display.polygon([(x - q(3), y - q(6)), (x + q(1), y - q(6)), (x, y - q(10))])
        display.set_pen(WHITE)
        display.circle(x, y - q(10), S)

def draw_workshop(x, b, lit, tick):
    w, hh = u(60), u(40)
    display.set_pen(BROWN)
    display.rectangle(x + w - u(18), b - hh - u(26), u(7), u(14))
    display.set_pen(RED)
    display.rectangle(x, b - hh, w, hh)
    display.set_pen(NAVY)
    display.polygon([(x - u(4), b - hh), (x + w + u(4), b - hh),
                     (x + w - u(8), b - hh - u(16)), (x + u(8), b - hh - u(16))])
    display.set_pen(WHITE)
    display.rectangle(x - u(4), b - hh - u(2), w + u(8), u(3))
    for wx in (x + u(8), x + u(26)):
        display.set_pen(WINDOW if lit else DARK)
        display.rectangle(wx, b - hh + u(8), u(12), u(12))
        display.set_pen(WHITE)
        display.rectangle(wx + u(5), b - hh + u(8), S, u(12))
        display.rectangle(wx, b - hh + u(13), u(12), S)
    display.set_pen(BROWN)
    display.rectangle(x + u(44), b - u(18), u(11), u(18))
    if lit:
        display.set_pen(SMOKE)
        for i in range(3):
            rise = ((tick // 40) + i * u(8)) % u(26)
            px = x + w - u(15) + int(math.sin((tick + i * 300) / 400) * u(3))
            display.circle(px, b - hh - u(28) - rise, u(2) + i * S)

TREE_DARK = pen(18, 92, 52)
TREE_LIGHT = pen(34, 132, 70)
TRUNK = pen(110, 70, 40)
BULB_PENS = (RED, YELLOW, pen(80, 180, 255), pen(255, 140, 200))

def draw_fir(x, b, h):
    """A simple cone tree: two shades of green and a snowy tip.
    x = middle, b = ground level, h = height (screen pixels)."""
    w = int(h * 0.32)
    top = b - h
    display.set_pen(TRUNK)
    display.rectangle(x - S, b - S, S * 2, S * 3)
    display.set_pen(TREE_DARK)
    display.polygon([(x - w, b), (x, b), (x, top)])
    display.set_pen(TREE_LIGHT)
    display.polygon([(x, b), (x + w, b), (x, top)])
    sw = max(S, int(w * 0.28))
    sy = top + int(h * 0.28)
    display.set_pen(SNOW)
    display.polygon([(x - sw, sy), (x + sw, sy), (x, top)])

def draw_xmas_tree(x, b, h, tick, lit=True):
    """The big tree: a cone with a gold star, and twinkling lights after dark."""
    draw_fir(x, b, h)
    top = b - h
    display.set_pen(YELLOW)
    r = u(4)
    display.polygon([(x, top - r), (x - r + S, top + r // 2), (x + r - S, top + r // 2)])
    display.polygon([(x, top + r - S), (x - r + S, top - r // 2), (x + r - S, top - r // 2)])
    if not lit:
        return
    for i, (fx, fy) in enumerate(((-0.12, 0.34), (0.10, 0.44), (-0.07, 0.56),
                                  (0.15, 0.66), (-0.18, 0.78), (0.04, 0.88))):
        if ((tick // 300) + i) % 3:
            display.set_pen(BULB_PENS[i % 4])
            display.circle(x + int(fx * h), top + int(fy * h), S)

def draw_pole(x, b):
    for i in range(8):
        display.set_pen(WHITE if i % 2 else RED)
        display.rectangle(x, b - u(52) + i * u(6), u(5), u(6))
    display.set_pen(RED)
    display.circle(x + u(2), b - u(54), u(4))

GIFT_PILE = ((-10.5, 0), (-3.5, 0), (3.5, 0), (10.5, 0),
             (-7, 1), (0, 1), (7, 1), (-3.5, 2), (3.5, 2), (0, 3))

def ribbon_text(ds, hv, tick):
    if ds > 10:
        base = "Elves are getting ready"
    elif ds >= 1:
        base = CAPTIONS[ds]
    elif hv < HOME_H:
        base = "Santa is delivering!"
    else:
        base = "Santa has been!"
    msgs = [base]
    if hv < HOME_H:
        if NAME:
            msgs += [NAME + " is on the Nice List!", "Santa is coming for " + NAME + "!"]
    else:
        if NAME:
            msgs.append("Merry Christmas, " + NAME + "!")
        msgs += NOTE_LINES
    return msgs[(tick // (RIBBON_SECONDS * 1000)) % len(msgs)]

# Every now and then an elf (or sometimes Santa!) pops out of the workshop
# door, has a little wander, and goes back inside.
visit_t0 = None
visit_kind = 0           # 0 = elf, 1 = Santa
visit_next = time.ticks_add(time.ticks_ms(), 6000)
DOOR_X = u(221)          # middle of the workshop door (drawn and painted)

def draw_visitor(base, tick):
    """Draw the current visitor; start a new visit when it's time."""
    global visit_t0, visit_kind, visit_next
    if visit_t0 is None:
        if time.ticks_diff(tick, visit_next) < 0:
            return
        visit_t0 = tick
        visit_kind = 1 if random.random() < 0.25 else 0
    t = time.ticks_diff(tick, visit_t0) / 1000      # seconds into the visit
    walk = u(74) if visit_kind == 0 else u(62)      # how far they wander
    # 0-1s door opens, 1-5s walk out, 5-8s stop (wave/hop), 8-12s walk back, 12-13s door shuts
    if t < 1:
        d = 0.0
    elif t < 5:
        d = (t - 1) / 4
    elif t < 8:
        d = 1.0
    elif t < 12:
        d = 1 - (t - 8) / 4
    elif t < 13:
        d = 0.0
    else:
        visit_t0 = None
        visit_next = time.ticks_add(tick, random.randint(VISIT_GAP[0], VISIT_GAP[1]) * 1000)
        return
    d = d * d * (3 - 2 * d)                          # gentle start and stop
    # open doorway (dark warm inside)
    display.set_pen(DARK)
    display.rectangle(DOOR_X - u(5), base - u(17), u(11), u(17))
    if t >= 12.6:
        return
    x = DOOR_X - int(d * walk)
    moving = 1 <= t < 5 or 8 <= t < 12
    if visit_kind == 0:
        draw_elf(x, base, tick, 3, 3 if moving else 6)
    else:
        bob = int(abs(math.sin(tick / 150)) * S * 2) if moving else 0
        draw_santa_standing(x, base - bob, tick)

def draw_sun_clouds(tick):
    x, y = u(58), u(128)
    display.set_pen(SUN_GLOW)
    display.circle(x, y, u(15))
    display.set_pen(SUN)
    display.circle(x, y, u(11))
    # two fluffy clouds drifting very slowly across
    for k, (cy, speed, size) in enumerate(((u(118), 90, 1.0), (u(146), 60, 0.8))):
        span = W + u(80)
        cx = (tick // speed + k * u(140)) % span - u(40)
        r = int(u(9) * size)
        display.set_pen(CLOUD_SHADE)
        display.rectangle(cx - r * 2, cy, r * 4, r)
        display.set_pen(CLOUD)
        display.circle(cx - r, cy, r)
        display.circle(cx + r, cy, r)
        display.circle(cx, cy - r // 2, int(r * 1.3))
        display.rectangle(cx - r * 2, cy, r * 4, r // 2)

def draw_moon():
    x, y = u(58), u(128)
    display.set_pen(MOON_GLOW)
    display.circle(x, y, u(14))
    display.set_pen(MOON)
    display.circle(x, y, u(10))
    display.set_pen(MOON_SHADE)
    display.circle(x - u(3), y - u(2), u(2))
    display.circle(x + u(3), y + u(3), u(2) - 1 if S == 1 else u(2))

def draw_village_screen(h, tick, preview, calm=False):
    hv = h
    if preview:
        hv = START_H - ((preview - 1) * 86400 + 43200) / 3600
    _ds = int(((START_H - hv) * 3600) // 86400) + 1 if hv < START_H else 0
    _bg = bg_name(_ds <= 10)
    painted = False
    if HAVE_JPEG and (USE_PAINTED or (calm and CALM_PAINTED)):
        ensure_bg(_bg)
        if BG.get(_bg) is None and is_day:      # day pictures missing? use night ones
            _bg = _bg.replace("day_", "")
            ensure_bg(_bg)
        painted = draw_painted(_bg)
    if not painted:
        draw_sky()
    if not calm:
        draw_header("NORTH POLE")

    # countdown card (shown at night too, so he can check the sleeps)
    label, value = status(hv)
    rrect(u(8), u(28) + S * 2, u(224), u(48), u(10), SHADOW)
    rrect(u(8), u(28), u(224), u(48), u(10), WHITE)
    ctext(label, W // 2, u(31), fit(label, u(208), 3), RED)
    sc = fit(value, u(208), 4)
    ctext(value, W // 2, u(48) + (4 - sc) * S, sc, NAVY)

    sec = (START_H - hv) * 3600
    ds = int(sec // 86400) + 1 if hv < START_H else 0
    gone = hv > START_H + 0.5
    p = 0.0
    if START_H - 0.5 <= hv <= START_H + 0.5:
        p = hv - (START_H - 0.5)

    # caption ribbon (rotates through messages every 4 seconds)
    if not calm:
        cap = ribbon_text(ds, hv, tick)
        csc = fit(cap, u(212), 2)
        rrect(u(8), u(80), u(224), u(18), u(6), YELLOW)
        ctext(cap, W // 2, u(80) + (u(18) - th(csc)) // 2 + 1, csc, INK)

    # drawn sky: sun and clouds by day, moon and twinkling stars at night
    if not painted:             # (the painted pictures have their own)
        if is_day:
            draw_sun_clouds(tick)
        else:
            draw_moon()
            display.set_pen(WHITE)
            for i, (sx, sy) in enumerate(STARS):
                if ((tick // 400) + i) % 4:
                    display.rectangle(u(sx), u(sy), S + 1, S + 1)

    base = u(196)
    if painted:
        if ds <= 10:
            draw_smoke(u(172), base, tick)      # the chimney puffs, drawn live
    else:
        # simple drawn scenery (used if the JPEGs are missing)
        display.set_pen(SNOW if is_day else SNOW_NIGHT)
        display.circle(u(40), u(232), u(46))
        display.circle(u(120), u(240), u(60))
        display.circle(u(200), u(232), u(46))
        display.rectangle(0, base, W, H - base)
        draw_pole(u(8), base)
        dark_out = not is_day
        draw_fir(u(52), base + u(2), u(18))
        draw_fir(u(70), base + u(5), u(24))
        draw_xmas_tree(u(110), base + u(4), u(44), tick, lit=dark_out)
        draw_fir(u(146), base + u(3), u(20))
        draw_workshop(u(172), base, ds <= 10, tick)

    # a visitor pops out of the workshop now and then (before the last 10 days)
    if VISITORS and ds > 10:
        draw_visitor(base, tick)

    # toy pile
    gifts = min(10, 11 - ds) if ds <= 8 else 0
    for i in range(gifts):
        dx, row = GIFT_PILE[i]
        gift_k(u(150) + int(dx * S * 2), base + u(3) - row * u(6), ELF_COLS[i % 6], 1.5)

    # reindeer + sleigh (lift off during the take-off window)
    if not gone:
        ox = int(p * p * u(110))
        oy = -int(p * p * u(100))
        deer = min(6, 7 - ds) if 0 < ds <= 6 or ds == 0 else 0
        for i in range(deer):
            draw_deer(u(26 + 12 * i) + ox, base + u(4) + oy, i == 0, tick)
        if ds <= 5:
            draw_sleigh_v(u(118) + ox, base - u(6) + oy, 1.4, p > 0, ds <= 3)
        if ds == 1 and p == 0:
            draw_santa_standing(u(100), base + u(5), tick)

    # elves (cheer louder once Santa has gone)
    elves = 3 if ds <= 5 else 2 if ds <= 7 else 1 if ds <= 9 else 0
    for i in range(elves):
        ex = u(96 + i * 28) + int(math.sin(tick / 600 + i * 2) * u(12))
        draw_elf(ex, base + u(8), tick, i, 9 if hv >= START_H else 4)

    # Christmas morning: glowing footprints lead to a gift with his name on
    if hv >= HOME_H:
        draw_morning_surprise(tick, calm)

    if not calm:
        _key = note_key_for(hv)
        if _key is not None:
            draw_envelope(u(196), u(104), _key not in opened, tick)
        if preview:
            text("PREVIEW: %d DAYS TO GO" % preview, u(10), u(122), 2, WHITE, SHADOW)

# ---------- Notes from Santa, certificate, magic stars, morning surprise ----------
PARCH = pen(252, 240, 210)
GOLDP = pen(214, 160, 40)
ENVC = pen(232, 214, 170)
FOOTC = pen(150, 170, 225)
GREYP = pen(150, 130, 110)

note_state = 0           # 0 = closed, 1 = Santa's note, 2 = the certificate
note_t0 = 0
opened = []              # notes he has already opened (so the envelope bounces for new ones)
last_note_key = None
GIFT_X = u(96)           # the special Christmas-morning gift
GIFT_Y = u(186)
foot_t0 = None

def note_key_for(hv):
    """Which note is on offer: 10..1 = days to go, 'morning' = Christmas morning."""
    if hv < START_H:
        d = int(((START_H - hv) * 3600) // 86400) + 1
        return d if d <= 10 else None
    if hv >= HOME_H:
        return "morning"
    return None

def note_body(key):
    if key == "morning":
        first = ("Merry Christmas, " + NAME + "!") if NAME else "Merry Christmas!"
        return first + " " + " ".join(NOTE_LINES)
    s = DAILY_NOTES.get(key, "Santa is thinking of you today.")
    return s.replace("{name}", NAME if NAME else "my friend")

def wrap(s, maxw, sc):
    lines = []
    cur = ""
    for w in s.split(" "):
        t = w if not cur else cur + " " + w
        if not cur or tw(t, sc) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def note_tap_zone(tx, ty, key):
    if key is None:
        return False
    if u(78) <= ty <= u(98):                       # the yellow ribbon
        return True
    if tx >= u(186) and u(98) <= ty <= u(130):     # the envelope
        return True
    if key == "morning" and abs(tx - GIFT_X) < u(20) and abs(ty - GIFT_Y) < u(24):
        return True                                # the special gift
    return False

def draw_envelope(x, y, unread, tick):
    if unread:
        y -= int(abs(math.sin(tick / 250)) * u(3))
    w, hh = u(28), u(19)
    display.set_pen(SHADOW)
    display.rectangle(x + S, y + S * 2, w, hh)
    display.set_pen(PARCH)
    display.rectangle(x, y, w, hh)
    display.set_pen(ENVC)
    display.polygon([(x, y), (x + w, y), (x + w // 2, y + hh * 6 // 10)])
    display.set_pen(GOLDP)
    display.line(x, y, x + w // 2, y + hh * 6 // 10)
    display.line(x + w, y, x + w // 2, y + hh * 6 // 10)
    display.set_pen(RED)
    display.circle(x + w // 2, y + hh * 6 // 10, u(3))
    if unread:
        display.set_pen(RED)
        display.circle(x + w, y, u(5))
        ctext("!", x + w, y - 4, 1, WHITE)

def draw_note_overlay(key):
    x, y, w, hh = u(10), u(28), u(220), u(178)
    rrect(x + S * 2, y + S * 3, w, hh, u(10), SHADOW)
    rrect(x, y, w, hh, u(10), GOLDP)
    rrect(x + S * 2, y + S * 2, w - S * 4, hh - S * 4, u(8), PARCH)
    title = "A NOTE FROM SANTA"
    ctext(title, W // 2, y + u(8), fit(title, u(200), 3), RED)
    display.set_pen(GOLDP)
    display.rectangle(x + u(20), y + u(25), w - u(40), S)
    body = note_body(key)
    lines = []
    sc = 2
    lh = 22
    for sc in (3, 2):
        lines = wrap(body, u(200), sc)
        lh = th(sc) + S * 3
        if len(lines) * lh <= u(116):
            break
    ty = y + u(32)
    for ln in lines:
        ctext(ln, W // 2, ty, sc, INK)
        ty += lh
    ctext("- Santa", W // 2, y + hh - u(34), 3, RED)
    ctext("tap to close", W // 2, y + hh - u(16), 1, GREYP)

def draw_certificate():
    ok = False
    if HAVE_JPEG:
        ensure_bg("certificate")
        ok = draw_painted("certificate")
    if not ok:
        rrect(u(6), u(6), u(228), u(228), u(12), GOLDP)
        rrect(u(10), u(10), u(220), u(220), u(10), PARCH)
        ctext("NICE LIST", W // 2, u(24), 6, RED)
        ctext("CERTIFICATE", W // 2, u(62), 3, NAVY)
        ctext("This is to certify that", W // 2, u(88), 2, INK)
        display.set_pen(GOLDP)
        display.rectangle(u(35), u(135.5), u(170), S)
        ctext("is officially on Santa's Nice List", W // 2, u(145), 2, INK)
        ctext("Santa is so proud of you!", W // 2, u(161), 2, RED)
        ctext("Santa Claus", W // 2, u(190), 4, RED)
    nm = NAME if NAME else "A Very Special Child"
    sc = fit(nm, u(180), 6)
    ctext(nm, W // 2, u(133) - th(sc), sc, NAVY)

# --- catch the falling magic stars ---
MS_TOP = u(104)
MS_BOTTOM = u(192)
FLY_MS = 4500
mstars = []              # [x, start tick, speed in px per ms, wobble phase]
magic_count = 0
flyby_t0 = None
next_spawn = 0

def magic_pos(m, tick):
    dt = time.ticks_diff(tick, m[1])
    return m[0] + int(math.sin(dt / 500 + m[3]) * u(10)), MS_TOP + int(dt * m[2])

def magic_update(tick, active):
    global next_spawn
    if not active:
        while mstars:
            mstars.pop()
        return
    for m in list(mstars):
        if magic_pos(m, tick)[1] > MS_BOTTOM:
            mstars.remove(m)
    if len(mstars) < 2 and time.ticks_diff(tick, next_spawn) >= 0:
        mstars.append([random.randint(u(30), u(210)), tick,
                       random.randint(30, 55) * S / 2000, random.random() * 6])
        next_spawn = time.ticks_add(tick, random.randint(1500, 4500))

def magic_hit(tx, ty, tick):
    """0 = missed, 1 = caught a star, 2 = caught the 10th (reward time!)."""
    global magic_count, flyby_t0
    for m in mstars:
        x, y = magic_pos(m, tick)
        if abs(tx - x) < u(18) and abs(ty - y) < u(18):
            mstars.remove(m)
            burst(x, y, 16)
            magic_count += 1
            if magic_count >= MAGIC_GOAL:
                magic_count = 0
                flyby_t0 = tick
                return 2
            return 1
    return 0

def draw_magic(tick):
    for m in mstars:
        x, y = magic_pos(m, tick)
        r = u(5) + int(math.sin(tick / 150 + m[3]) * S)
        display.set_pen(GLOW)
        display.circle(x, y, r + S * 2)
        display.set_pen(YELLOW)
        display.polygon([(x, y - r - S), (x + r // 2, y), (x, y + r + S), (x - r // 2, y)])
        display.polygon([(x - r - S, y), (x, y - r // 2), (x + r + S, y), (x, y + r // 2)])
    s = "STARS %d/%d" % (magic_count, MAGIC_GOAL)
    rrect(u(8), u(101), tw(s, 2) + u(10), u(14), u(6), NAVY)
    text(s, u(13), u(101) + 6, 2, YELLOW)

def draw_flyby(tick):
    global flyby_t0
    if flyby_t0 is None:
        return
    dt = time.ticks_diff(tick, flyby_t0)
    if dt > FLY_MS:
        flyby_t0 = None
        return
    x = W + u(50) - int(dt / FLY_MS * (W + u(130)))
    y = u(124) + int(math.sin(dt / 250) * u(6))
    for i in range(3):
        draw_deer(x - u(28 + 12 * i), y + u(10), i == 0, tick)
    draw_sleigh_v(x, y, 1.4, True, True)
    if random.randint(0, 3) == 0:
        burst(x + u(10), y + u(4), 3)

# --- Christmas morning: glowing footprints lead to a gift with his name ---
def draw_morning_surprise(tick, calm):
    global foot_t0
    if foot_t0 is None:
        foot_t0 = tick
    n = min(8, time.ticks_diff(tick, foot_t0) // 450 + 1)
    for i in range(n):
        x = u(214) - i * u(14)
        y = u(204) + (u(3) if i % 2 else -u(3))
        display.set_pen(FOOTC)
        display.circle(x, y, u(2))
        display.circle(x - u(3), y - u(2), S)
        display.circle(x - u(3), y, S)
        display.circle(x - u(3), y + u(2), S)
        if ((tick // 300) + i) % 4 == 0:
            display.set_pen(YELLOW)
            display.circle(x, y - u(5), S)
    bob = int(math.sin(tick / 300) * u(2))
    display.set_pen(GLOW)
    display.circle(GIFT_X, GIFT_Y + bob - u(1), u(15) + int(math.sin(tick / 250) * S))
    gift_k(GIFT_X, GIFT_Y + bob, RED, 3.0)
    display.set_pen(YELLOW)
    display.circle(GIFT_X - u(3), GIFT_Y + bob - u(7), u(3))
    display.circle(GIFT_X + u(3), GIFT_Y + bob - u(7), u(3))
    if not calm:
        tag = ("For " + NAME) if NAME else "For you!"
        ctext(tag, GIFT_X, GIFT_Y + bob - u(26), fit(tag, u(80), 2), WHITE, SHADOW)
    if random.randint(0, 12) == 0:
        burst(GIFT_X, GIFT_Y + bob - u(6), 4)

def hour_in(hr, a, b):
    return (a <= hr < b) if a < b else (hr >= a or hr < b)

def set_backlight(v):
    try:
        presto.set_backlight(v)
    except Exception:
        pass

# ---------- Sound: the Presto's piezo speaker is on GPIO 43 ----------
try:
    buzzer = machine.PWM(machine.Pin(43))
    buzzer.duty_u16(0)
except Exception as e:
    print("No piezo:", e)
    buzzer = None

NOTES = {"C4": 262, "D4": 294, "E4": 330, "F4": 349, "G4": 392, "A4": 440,
         "B4": 494, "C5": 523, "D5": 587, "E5": 659, "G5": 784, "C6": 1047, "R": 0}

def tune(spec, unit=150):
    """'E4:1 G4:2 R:1' -> [(freq, ms), ...] with a tiny gap after each note."""
    out = []
    for item in spec.split():
        n, d = item.split(":")
        ms = int(float(d) * unit)
        if NOTES[n]:
            out.append((NOTES[n], ms - 30))
            out.append((0, 30))
        else:
            out.append((0, ms))
    return out

JINGLE = tune("E4:1 E4:1 E4:2 E4:1 E4:1 E4:2 E4:1 G4:1 C4:1.5 D4:0.5 E4:4 "
              "F4:1 F4:1 F4:1.5 F4:0.5 F4:1 E4:1 E4:1 E4:0.5 E4:0.5 D4:1 D4:1 "
              "E4:1 D4:2 G4:2")
CHIME = tune("C5:1 E5:1 G5:2", 110)
DING = tune("C6:1", 110)
WHOOSH = [(300 + i * 110, 28) for i in range(14)]
FANFARE = (tune("C5:1 E5:1 G5:1 C6:2 R:1", 120) + JINGLE +
           tune("G5:1 C6:3", 150))
PENT = ("C5", "D5", "E5", "G5", "C6")

try:
    note_timer = machine.Timer(-1)
except Exception:
    try:
        note_timer = machine.Timer()
    except Exception:
        note_timer = None

song = []
song_i = 0
song_next = 0

def _note_step(_t=None):
    """Play the next note, then ask the timer to call us again when it ends."""
    global song_i
    if buzzer is None:
        return
    if song_i >= len(song):
        buzzer.duty_u16(0)
        return
    f, ms = song[song_i]
    song_i += 1
    if f:
        buzzer.freq(f)
        buzzer.duty_u16(PIEZO_DUTY)
    else:
        buzzer.duty_u16(0)
    note_timer.init(period=max(1, int(ms)), mode=machine.Timer.ONE_SHOT,
                    callback=_note_step)

def playing():
    return song_i < len(song)

def play(notes):
    global song, song_i, song_next
    if buzzer is None or not SOUND_ON:
        return
    if note_timer is not None:
        try:
            note_timer.deinit()
        except Exception:
            pass
        song = notes
        song_i = 0
        _note_step()
    else:                                   # no timer: advance once per frame
        song = notes
        song_i = 0
        song_next = time.ticks_ms()

def magic_chime():
    i = random.randint(0, 2)
    play(tune("%s:1 %s:1 %s:2" % (PENT[i], PENT[i + 1], PENT[i + 2]), 90))

def sound_update(tick, enabled):
    """Stop the music when it should be quiet (and drive it if there is no timer)."""
    global song, song_i, song_next
    if buzzer is None:
        return
    if not enabled:
        if playing():
            if note_timer is not None:
                try:
                    note_timer.deinit()
                except Exception:
                    pass
            song = []
            song_i = 0
            buzzer.duty_u16(0)
        return
    if note_timer is None and playing() and time.ticks_diff(tick, song_next) >= 0:
        f, ms = song[song_i]
        song_i += 1
        if f:
            buzzer.freq(f)
            buzzer.duty_u16(PIEZO_DUTY)
        else:
            buzzer.duty_u16(0)
        song_next = time.ticks_add(tick, ms)
        if song_i >= len(song):
            buzzer.duty_u16(0)

# ---------- Sparkles and shooting stars ----------
SPARKS = []     # [x, y, vx, vy, life, colour]

def burst(x, y, n=20):
    for _ in range(n):
        if len(SPARKS) > 120:
            break
        a = random.random() * 6.283
        sp = random.randint(2, 7) * S / 2 + 1
        SPARKS.append([x, y, math.cos(a) * sp, math.sin(a) * sp - S,
                       random.randint(14, 28), TRAIL_COLS[random.randint(0, 5)]])

def draw_sparks():
    alive = []
    for p in SPARKS:
        p[0] += p[2]
        p[1] += p[3]
        p[3] += 0.25
        p[4] -= 1
        if p[4] > 0:
            display.set_pen(p[5])
            sz = S + 1 if p[4] > 8 else S
            display.rectangle(int(p[0]), int(p[1]), sz, sz)
            alive.append(p)
    SPARKS[:] = alive

star = None

def draw_shooting_star():
    global star
    if star is None:
        if random.randint(0, 300) == 0:
            star = [random.randint(u(20), u(140)), u(101), 4 * S, 2 * S, 0]
        return
    x, y, vx, vy, age = star
    for k in range(6):
        display.set_pen(WHITE if k < 2 else YELLOW)
        sz = S + 1 if k < 3 else S
        display.rectangle(int(x - vx * k * 0.7), int(y - vy * k * 0.7), sz, sz)
    star = [x + vx, y + vy, vx, vy, age + 1]
    if age > 22 or y > u(150):
        star = None

# ---------- Rear ambient lights (7 zones) ----------
def hsv_rgb(hh, s, v):
    i = int(hh * 6) % 6
    f = hh * 6 - int(hh * 6)
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    return ((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))[i]

def set_leds(level, tick, mode, flash=False):
    """mode 0 = warm gold twinkle, 1 = red/green fade, 2 = rainbow chase,
    3 = Rudolph's nose (slow red pulse)."""
    try:
        for i in range(7):
            if flash:
                r, g, b = 1.0, 1.0, 0.9
            elif mode == 0:
                t = 0.35 + 0.65 * (math.sin(tick / 700 + i * 1.3) + 1) / 2
                r, g, b = t, 0.45 * t, 0.05
            elif mode == 1:
                t = (math.sin(tick / 600 + i * 0.9) + 1) / 2
                r, g, b = t, 0.8 * (1 - t), 0
            elif mode == 3:
                t = 0.2 + 0.8 * (math.sin(tick / 500 + i * 0.25) + 1) / 2
                r, g, b = t, 0.03 * t, 0.03 * t
            elif mode == 4:
                # night light: soft gold, rose and lavender drifting slowly,
                # with a slow "breathing" swell (about 10 seconds a breath)
                breath = 0.55 + 0.45 * (math.sin(tick / 1600) + 1) / 2
                hue = (0.08 + 0.12 * math.sin(tick / 9000 + i * 0.6)) % 1.0
                if hue < 0:
                    hue += 1.0
                r, g, b = hsv_rgb((hue - 0.12) % 1.0, 0.55, breath)
            else:
                r, g, b = hsv_rgb((tick / 2500 + i / 7) % 1.0, 1.0, 1.0)
            presto.set_led_rgb(i, int(255 * r * level), int(255 * g * level),
                               int(255 * b * level))
    except Exception:
        pass

# ---------- Room lights: talks to the Plasma 2350 W over Wi-Fi ----------
LIGHT_EFFECTS = (("twinkle", "TWINKLE"), ("rainbow", "RAINBOW"),
                 ("spiral", "SPIRAL"),
                 ("christmas", "CHRISTMAS"), ("candy", "CANDY CANE"),
                 ("snow", "SNOWFALL"), ("fire", "COSY FIRE"),
                 ("santa", "MAGIC"), ("nightlight", "NIGHT LIGHT"))
LIGHT_SWATCHES = ((232, 52, 60), (255, 140, 30), (255, 200, 50), (52, 190, 98),
                  (60, 150, 255), (140, 80, 220), (255, 120, 180), (255, 190, 120))
SWATCH_PENS = [pen(*c) for c in LIGHT_SWATCHES]
EFF_Y, EFF_STEP, EFF_H = u(38), u(21), u(18)   # effect buttons: top, row spacing, height
LIGHTS_BG = pen(22, 28, 74)
lights_addr = None        # (address, port) of the Plasma once we know it
lights_state = None       # what the Plasma last told us it's doing
lights_finder = None
lights_find_next = 0
lights_fails = 0
lights_ui = False
if ROOM_LIGHTS and ROOM_LIGHTS_IP:
    _h, _, _p = ROOM_LIGHTS_IP.partition(":")
    lights_addr = (_h, int(_p) if _p else 80)

def lights_find(tick):
    """Look for the Plasma on the network without holding up the screen."""
    global lights_finder, lights_find_next, lights_addr
    if lights_addr or not ROOM_LIGHTS or not net_ok:
        return
    try:
        if lights_finder is None:
            lights_finder = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                lights_finder.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_BROADCAST", 0x20), 1)
            except Exception:
                pass
            lights_finder.setblocking(False)
        if time.ticks_diff(tick, lights_find_next) >= 0:
            lights_find_next = time.ticks_add(tick, 5000)
            lights_finder.sendto(b"SANTALIGHTS?", ("255.255.255.255", 5005))
    except Exception:
        return
    try:
        data, addr = lights_finder.recvfrom(64)
    except Exception:
        return
    if data.startswith(b"SANTALIGHTS!"):
        lights_addr = (addr[0], 80)
        print("Found the room lights at", addr[0])
        lights_send("state")
        try:
            lights_finder.close()
        except Exception:
            pass
        lights_finder = None

def lights_send(query):
    """Send one command to the lights (takes a moment). Returns True if they answered."""
    global lights_state, lights_fails, lights_addr
    if not lights_addr:
        return False
    s = None
    try:
        ai = socket.getaddrinfo(lights_addr[0], lights_addr[1])[0][-1]
        s = socket.socket()
        s.settimeout(1.5)
        s.connect(ai)
        s.send(("GET /%s HTTP/1.0\r\nHost: lights\r\n\r\n" % query).encode())
        data = b""
        while len(data) < 4096:
            chunk = s.recv(512)
            if not chunk:
                break
            data += chunk
        lights_state = json.loads(data.split(b"\r\n\r\n", 1)[1])
        lights_fails = 0
        return True
    except Exception as e:
        print("Room lights didn't answer:", e)
        lights_fails += 1
        if lights_fails >= 3 and not ROOM_LIGHTS_IP:
            lights_addr = None        # look for them again (their address may have changed)
        return False
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:
                pass

def draw_lights_screen():
    display.set_pen(LIGHTS_BG)
    display.clear()
    draw_header("ROOM LIGHTS")
    st = lights_state or {}
    if not lights_addr:
        msg = "Looking for the lights..."
    elif lights_state is None:
        msg = "Lights found - tap to change them"
    else:
        msg = "Tap to change the lights"
    ctext(msg, W // 2, u(29), 1, WHITE)
    mode = st.get("mode")
    sc = min(fit(label, u(100), 3) for m, label in LIGHT_EFFECTS)
    n = len(LIGHT_EFFECTS)
    for idx, (m, label) in enumerate(LIGHT_EFFECTS):
        x = u(8) + (idx % 2) * u(116)
        y = EFF_Y + (idx // 2) * EFF_STEP
        w = u(108) if not (idx == n - 1 and n % 2) else W - u(16)   # odd one out: full width
        draw_button(x, y, w, EFF_H, label, ORANGE if m == mode else BLUE, sc)
    for i, p in enumerate(SWATCH_PENS):
        cx, cy = u(22) + i * u(28), u(152)
        c = LIGHT_SWATCHES[i]
        if mode == "colour" and (st.get("r"), st.get("g"), st.get("b")) == c:
            display.set_pen(WHITE)
            display.circle(cx, cy, u(12))
        display.set_pen(p)
        display.circle(cx, cy, u(10))
    sc = fit("BRIGHTER", u(60), 3)
    draw_button(u(8), u(171), u(68), u(22), "DIMMER", PURPLE, sc)
    draw_button(u(86), u(171), u(68), u(22), "OFF", RED if mode == "off" else NAVY, sc)
    draw_button(u(164), u(171), u(68), u(22), "BRIGHTER", PURPLE, sc)
    if "bright" in st:
        ctext("Brightness %d%%" % int(st["bright"] * 100 + 0.5), W // 2, u(199), 1, WHITE)
    draw_button(u(8), u(214), W - u(16), u(20), "BACK", BLUE)

def lights_tap(tx, ty):
    """Handle a tap on the lights screen. Returns False when it should close."""
    if ty > u(208):
        return False
    st = lights_state or {}
    bright = st.get("bright", 0.4)
    q = None
    rows = (len(LIGHT_EFFECTS) + 1) // 2
    if EFF_Y <= ty < EFF_Y + rows * EFF_STEP:
        idx = min(len(LIGHT_EFFECTS) - 1,
                  (ty - EFF_Y) // EFF_STEP * 2 + (0 if tx < W // 2 else 1))
        q = "api?mode=" + LIGHT_EFFECTS[idx][0]
    elif abs(ty - u(152)) <= u(14):
        i = max(0, min(7, (tx - u(8)) // u(28)))
        r, g, b = LIGHT_SWATCHES[i]
        q = "api?r=%d&g=%d&b=%d" % (r, g, b)
    elif u(168) <= ty <= u(196):
        if tx < u(81):
            q = "api?bright=%.2f" % max(0.05, bright - 0.1)
        elif tx < u(159):
            q = "api?mode=off"
        else:
            q = "api?bright=%.2f" % min(1.0, bright + 0.1)
            if st.get("mode") == "off":
                q += "&mode=twinkle"
    if q:
        burst(tx, ty, 8)
        lights_send(q)
    return True

# ---------- On-screen settings page ----------
SET_ROW = pen(34, 42, 100)
SET_OFF = pen(90, 96, 130)
SET_Y, SET_STEP, SET_H, SET_PER_PAGE = u(38), u(21), u(18), 8
settings_ui = False
settings_pg = 0
set_taps = 0
set_tap_t0 = 0

def fmt_time(hr):
    hr = round(hr * 60) / 60 % 24
    hh, mm = int(hr), int(round((hr - int(hr)) * 60)) % 60
    return "%d:%02d%s" % (hh % 12 or 12, mm, "am" if hh < 12 else "pm")

def setting_text(kind, v):
    if kind == "time":
        return fmt_time(v)
    if kind == "pct":
        return "%d%%" % int(v * 100 + 0.5)
    return "%d" % v

def draw_settings_screen():
    display.set_pen(LIGHTS_BG)
    display.clear()
    draw_header("SETTINGS")
    pages = (len(SETTINGS_ITEMS) + SET_PER_PAGE - 1) // SET_PER_PAGE
    ctext("Page %d of %d" % (settings_pg + 1, pages),
          W // 2, u(28), 1, WHITE)
    for r in range(SET_PER_PAGE):
        n = settings_pg * SET_PER_PAGE + r
        if n >= len(SETTINGS_ITEMS):
            break
        name, label, kind, lo, hi, step = SETTINGS_ITEMS[n]
        y = SET_Y + r * SET_STEP
        rrect(u(6), y, u(228), SET_H, u(5), SET_ROW)
        text(label, u(12), y + (SET_H - th(2)) // 2 + 1, 2, WHITE)
        v = globals()[name]
        if kind == "bool":
            draw_button(u(176), y + S, u(56), SET_H - S * 2, "ON" if v else "OFF",
                        GREEN if v else SET_OFF)
        else:
            ctext(setting_text(kind, v), u(150), y + (SET_H - th(2)) // 2 + 1, 2, YELLOW)
            draw_button(u(176), y + S, u(26), SET_H - S * 2, "-", PURPLE)
            draw_button(u(206), y + S, u(26), SET_H - S * 2, "+", PURPLE)
    by = u(214)
    draw_button(u(8), by, u(50), u(20), "<", BLUE)
    draw_button(u(66), by, u(50), u(20), "RESET", RED)
    draw_button(u(124), by, u(50), u(20), "SAVE", GREEN)
    draw_button(u(182), by, u(50), u(20), ">", BLUE)

def settings_tap(tx, ty):
    """Handle a tap on the settings page. Returns False when it should close."""
    global settings_pg
    pages = (len(SETTINGS_ITEMS) + SET_PER_PAGE - 1) // SET_PER_PAGE
    if ty > u(208):
        if tx < u(62):
            settings_pg = (settings_pg - 1) % pages
        elif tx < u(120):
            for k, v in SETTINGS_DEFAULTS.items():
                globals()[k] = v
            try:
                import os
                os.remove(SETTINGS_FILE)
            except Exception:
                pass
        elif tx < u(178):
            save_settings()
            return False
        else:
            settings_pg = (settings_pg + 1) % pages
        return True
    if SET_Y <= ty < SET_Y + SET_PER_PAGE * SET_STEP:
        n = settings_pg * SET_PER_PAGE + (ty - SET_Y) // SET_STEP
        if n >= len(SETTINGS_ITEMS):
            return True
        name, label, kind, lo, hi, step = SETTINGS_ITEMS[n]
        v = globals()[name]
        if kind == "bool":
            globals()[name] = not v
        elif tx >= u(174):
            d = step if tx >= u(204) else -step
            if kind == "time":
                v = round(((v + d) % 24) * 100) / 100
            else:
                v = max(lo, min(hi, round((v + d) * 100) / 100))
                if kind == "num":
                    v = int(v)
            globals()[name] = v
        burst(tx, ty, 6)
    return True

# The lights run on their own timer (25 times a second) so they glow smoothly
# whatever the screen's frame rate is. The main loop just says what it wants.
led_mode = 0
led_level = 0.0
led_zero = False
flash_until = time.ticks_ms()
try:
    led_timer = machine.Timer(-1)
except Exception:
    try:
        led_timer = machine.Timer()
    except Exception:
        led_timer = None

led_shown = 0.0         # the brightness actually showing; eases towards led_level
led_last = time.ticks_ms()

def _led_tick(_t=None):
    global led_zero, led_shown, led_last
    now = time.ticks_ms()
    led_last = now
    flash = time.ticks_diff(flash_until, now) > 0
    # ease brightness changes so the lights never jump (about half a second)
    led_shown += (led_level - led_shown) * 0.08
    if abs(led_level - led_shown) < 0.003:
        led_shown = led_level
    if led_shown <= 0.002 and not flash:
        if led_zero:
            return                          # already off, nothing to write
        led_zero = True
        led_shown = 0.0
    else:
        led_zero = False
    set_leds(led_shown, now, led_mode, flash)

def leds(level, mode):
    global led_level, led_mode
    led_level = level
    led_mode = mode
    if led_timer is None:
        _led_tick()                         # no timer: update once per frame

if led_timer is not None:
    led_timer.init(period=20, mode=machine.Timer.PERIODIC, callback=_led_tick)

# ---------- Touch: poll several times per frame so quick taps aren't missed ----------
was_down = False
tap_pending = None
touch_div = 1            # becomes 2 if the touch chip reports 480x480 positions

def touch_xy(x, y):
    """Turn a touch position into screen pixels (handles half resolution)."""
    global touch_div
    if x >= W or y >= H:
        touch_div = 2
    if HALF_RES:
        print("tap", x, y)   # handy for checking in Thonny
    return x // touch_div, y // touch_div

def poll_touch():
    global was_down, tap_pending
    presto.touch.poll()
    d = bool(presto.touch.state)
    if d and not was_down:
        tap_pending = touch_xy(presto.touch.x, presto.touch.y)
    was_down = d
    # if drawing has held up the light timer, catch the lights up now
    if time.ticks_diff(time.ticks_ms(), led_last) > 25:
        _led_tick()

# ---------- Main loop ----------
demo = not synced
demo_t0 = time.ticks_ms()
page = 1                 # start on the North Pole screen
preview = 0              # 0 = live; 10..1 = preview a day of the countdown
base_epoch = trip_base() if synced else 0
manual_page_t0 = None    # when someone last switched screens by hand
last_touch = None
last_sync = time.ticks_ms()
asleep = False
glow_on = False
backlight = None
booting = True
prev_h = None
last_cities = None
last_bed_lights = None
last_active = time.ticks_ms()   # last tap (or morning wake-up), for DAY_SLEEP
was_night = False
asleep_night = False            # did this sleep include night-time?
last_frame_ms = time.ticks_ms()
last_draw = time.ticks_add(time.ticks_ms(), -100000)
avg_ms = 100.0
fps_report = time.ticks_ms()

while True:
    tick = time.ticks_ms()

    poll_touch()
    tapped = tap_pending is not None
    tx = ty = 0
    if tapped:
        last_touch = tick
        tx, ty = tap_pending
        tap_pending = None
    avg_ms = avg_ms * 0.9 + time.ticks_diff(tick, last_frame_ms) * 0.1
    last_frame_ms = tick

    if demo:
        frac = (time.ticks_diff(tick, demo_t0) / 1000 / DEMO_SECONDS) % 1.0
        h = START_H - 1 + frac * (END_H - START_H + 2)
    else:
        h = (time.time() - base_epoch) / 3600
    hv = START_H - ((preview - 1) * 86400 + 43200) / 3600 if preview else h

    # --- bedtime: screen off overnight, tap to peek ---
    local_hr = ((time.time() / 3600) + UTC_OFFSET_H) % 24
    lights_find(tick)
    bed_lights = synced and hour_in(local_hr, NIGHT_START, NIGHT_LIGHT_UNTIL)
    if (ROOM_LIGHTS_BEDTIME and lights_addr and last_bed_lights is not None
            and bed_lights != last_bed_lights):
        lights_send("api?mode=nightlight" if bed_lights else "api?mode=off")
    last_bed_lights = bed_lights
    recent = (last_touch is not None and
              time.ticks_diff(tick, last_touch) < WAKE_SECONDS * 1000)
    is_day = synced and hour_in(local_hr, DAY_FROM, DAY_TO)
    night = synced and not demo and hour_in(local_hr, NIGHT_START, NIGHT_END)
    woke = asleep            # a tap on a sleeping screen only wakes it
    if was_night and not night:
        last_active = tick   # morning: give him a fresh screen
    was_night = night
    if tapped:
        last_active = tick
    idle = (DAY_SLEEP and DAY_SLEEP_MINUTES > 0 and not night and not demo and
            time.ticks_diff(tick, last_active) > DAY_SLEEP_MINUTES * 60000)
    if (night and not recent and not settings_ui and not lights_ui) or idle:
        asleep_night = asleep_night or night
        if not asleep:
            asleep = True
            note_state = 0
            set_backlight(0)
            leds(0, 0)
            sound_update(tick, False)
        # Rudolph's nose: a very faint red glow while Santa passes over the UK
        glow = NIGHT_NOSE_GLOW and abs(h - HOME_H) < 0.3
        # sleepy night light: slow, soft colours from bedtime until midnight
        nl = NIGHT_LIGHT and hour_in(local_hr, NIGHT_START, NIGHT_LIGHT_UNTIL)
        if glow:
            leds(NIGHT_GLOW_LEVEL, 3)
        elif nl:
            # fade out gently over the last 15 minutes
            left_h = (NIGHT_LIGHT_UNTIL - local_hr) % 24
            leds(NIGHT_LIGHT_LEVEL * min(1.0, left_h / 0.25), 4)
        elif glow_on:
            leds(0, 0)
        glow_on = glow or nl
        time.sleep(0.1)
        continue
    glow_on = False
    morning = False
    if asleep:
        asleep = False
        backlight = None
        morning = asleep_night and not night  # woke because night ended, not a tap
        asleep_night = False

    # night-light peek: if he taps at night we show a calm picture with no text
    calm = night
    dim = synced and not demo and (hour_in(local_hr, DIM_FROM, NIGHT_START) or night)
    sound_ok = SOUND_ON and (NIGHT_SOUNDS or not (night or dim))
    want = 0.5 if settings_ui else (NIGHT_SCREEN_LEVEL if calm else (0.35 if dim else 1.0))
    if want != backlight:
        set_backlight(want)
        backlight = want

    # --- notes: a chime when a new day's note arrives ---
    key = note_key_for(hv)
    if key != last_note_key:
        if last_note_key is not None and key is not None and sound_ok:
            play(CHIME)
        last_note_key = key
    if note_state and time.ticks_diff(tick, note_t0) > 60000:
        note_state = 0

    # --- touch: buttons, notes, stars, or a sprinkle of magic ---
    night_ui = calm and NIGHT_BUTTONS        # buttons still work in the night peek
    if lights_ui and ((calm and not NIGHT_BUTTONS) or
                      time.ticks_diff(tick, last_active) > 60000):
        lights_ui = False                    # close after a minute untouched
    if settings_ui and time.ticks_diff(tick, last_active) > 90000:
        settings_ui = False                  # close (and keep the changes) when left
        save_settings()
    # ten quick taps on the title bar open the settings page
    if (tapped and not woke and not settings_ui and SETTINGS_PAGE
            and ty < u(26)):
        if time.ticks_diff(tick, set_tap_t0) > 6000:
            set_taps = 0
            set_tap_t0 = tick
        set_taps += 1
        if set_taps >= SETTINGS_TAPS:
            set_taps = 0
            settings_ui = True
            settings_pg = 0
            lights_ui = False
            note_state = 0
            tapped = False
    if tapped and not woke and settings_ui:
        settings_ui = settings_tap(tx, ty)
    elif tapped and not woke and (not calm or night_ui) and lights_ui:
        lights_ui = lights_tap(tx, ty)
        if sound_ok:
            magic_chime()
    elif tapped and not woke and (not calm or (night_ui and ty > u(208))):
        if note_state:
            # tap closes the note; on Christmas morning it goes on to the certificate
            if note_state == 1 and key == "morning":
                note_state = 2
                note_t0 = tick
            else:
                note_state = 0
        elif ty > u(208):
            lights_x = u(159) if DEMO_BUTTON else u(175)
            if ROOM_LIGHTS and tx >= lights_x:
                lights_ui = True
                if lights_addr:
                    lights_send("state")
            elif DEMO_BUTTON and tx < (u(80) if ROOM_LIGHTS else W // 2):
                demo = not demo
                demo_t0 = tick
            else:
                page = 1 - page
                manual_page_t0 = tick
        elif page == 1 and note_tap_zone(tx, ty, key):
            note_state = 1
            note_t0 = tick
            if key not in opened:
                opened.append(key)
            burst(tx, ty, 10)
            if sound_ok:
                play(CHIME)
        else:
            r = magic_hit(tx, ty, tick) if page == 1 and STAR_GAME else 0
            if r == 2:
                play(WHOOSH + JINGLE)       # ten stars: the reindeer fly past!
                flash_until = time.ticks_add(tick, 1500)
            elif r == 1:
                flash_until = time.ticks_add(tick, 300)
                if sound_ok:
                    magic_chime()
            else:
                burst(tx, ty)
                flash_until = time.ticks_add(tick, 400)
                if sound_ok:
                    magic_chime()

    # --- little events ---
    if booting:
        booting = False
        if sound_ok:
            play(CHIME)
    if morning and not demo and HOME_H <= h <= HOME_H + 20:
        play(FANFARE)                       # Christmas morning!
        burst(W // 2, H // 3, 60)
        flash_until = time.ticks_add(tick, 4000)
        note_state = 2                      # show his Nice List certificate
        note_t0 = tick
        foot_t0 = None
    if prev_h is not None and prev_h < START_H - 0.5 <= h and sound_ok:
        play(WHOOSH + JINGLE)               # take-off!
        flash_until = time.ticks_add(tick, 1500)
    prev_h = h
    cities = 0
    for hr_ in HOURS:
        if hr_ <= h:
            cities += 1
    if last_cities is not None and cities > last_cities and sound_ok and not playing():
        play(DING)
    last_cities = cities

    # --- keep the clock right, and pick the sensible screen automatically ---
    if synced and time.ticks_diff(tick, last_sync) > 6 * 3600 * 1000:
        last_sync = tick
        try:
            ntptime.settime()
        except Exception:
            pass
    if (manual_page_t0 is not None and
            time.ticks_diff(tick, manual_page_t0) > 300000):
        manual_page_t0 = None
    if not demo and manual_page_t0 is None and not preview:
        # North Pole until take-off, the map while Santa travels,
        # then back to the North Pole once he has been
        page = 0 if START_H + 0.5 <= h < HOME_H else 1

    magic_update(tick, STAR_GAME and page == 1 and not calm and not note_state)

    # --- quiet: after a minute untouched, hold the picture still ---
    quiet = (QUIET_SECONDS > 0 and not calm and not demo and not note_state
             and not SPARKS and not morning
             and time.ticks_diff(tick, last_active) > QUIET_SECONDS * 1000)
    redraw = not quiet or time.ticks_diff(tick, last_draw) >= QUIET_REDRAW * 1000

    # --- draw ---
    if not redraw:
        pass
    elif settings_ui:
        draw_settings_screen()
        draw_sparks()
    elif lights_ui:
        draw_lights_screen()
        draw_sparks()
    elif calm:
        if (page == 0) if night_ui else (START_H <= h <= END_H + 0.5):
            draw_map_screen(h, tick, True)
        else:
            draw_village_screen(h, tick, preview, True)
        draw_snow()
        if night_ui:
            draw_buttons(demo, page)
    else:
        if page == 0:
            draw_map_screen(h, tick)
        else:
            draw_village_screen(h, tick, preview)
        draw_buttons(demo, page)
        draw_snow()
        if page == 1:
            draw_shooting_star()
            if STAR_GAME:
                draw_magic(tick)
                draw_flyby(tick)
        if note_state == 1:
            draw_note_overlay(key)
        elif note_state == 2:
            draw_certificate()
        draw_sparks()

    # --- lights and sound ---
    left = START_H - hv
    if HOME_H - 1 <= hv <= HOME_H + 0.5:
        mode = 3                            # Rudolph's nose glows as Santa nears the UK
    else:
        mode = 2 if left <= 0.5 else (1 if left < 120 else 0)
    if calm:
        if abs(h - HOME_H) < 1:
            leds(NIGHT_GLOW_LEVEL + 0.04, 3)
        elif NIGHT_LIGHT and hour_in(local_hr, NIGHT_START, NIGHT_LIGHT_UNTIL):
            leds(NIGHT_LIGHT_LEVEL, 4)
        else:
            leds(NIGHT_GLOW_LEVEL + 0.04, 0)
    elif LIGHTS_WHEN_DARK and is_day:
        leds(0, mode)                       # daytime: lights off
    else:
        leds(0.2 if dim else LIGHT_LEVEL, mode)
    sound_update(tick, sound_ok)

    if not redraw:
        # holding still: just watch for taps and let the light timer run
        for _ in range(5):
            poll_touch()
            if tap_pending is not None:
                break
            time.sleep(0.02)
        continue
    last_draw = tick
    if SHOW_FPS and not calm:
        text("%d fps" % int(1000 / max(1, avg_ms)), 4, 48, 1, WHITE, SHADOW)
        if time.ticks_diff(tick, fps_report) > 3000:
            fps_report = tick
            print("frame %d ms (%d fps)" % (int(avg_ms), int(1000 / max(1, avg_ms))))

    poll_touch()
    presto.update()
    poll_touch()
    time.sleep(0.001)
