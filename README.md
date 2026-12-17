# 🎅 Santa Tracker for the Pimoroni Presto

A bright, cartoon-style Santa tracker for the [Pimoroni Presto](https://shop.pimoroni.com/products/presto)
(RP2350, 480×480 touchscreen, 7 rear RGB lights, piezo speaker), written in MicroPython.
It's inspired by Google's Santa Tracker.

I made it to sit in my young son's bedroom and build up the excitement before Christmas. He's had
a hard year, so I wanted something a bit magical. I'm sharing it in case it brings the same joy to
someone else's house, and I'd love help making it better (see [Known bugs](#known-bugs-and-limitations)).

| North Pole by day | North Pole at night | 5 sleeps to go |
|---|---|---|
| ![North Pole by day](screenshots/north-pole-day.png) | ![North Pole at night](screenshots/north-pole-night.png) | ![Five sleeps to go](screenshots/countdown-5-sleeps.png) |
| **A note from Santa** | **Christmas Eve: the world map** | **Christmas morning** |
| ![Note from Santa](screenshots/note-from-santa.png) | ![World map](screenshots/world-map-christmas-eve.png) | ![Christmas morning](screenshots/christmas-morning.png) |

> The screenshots come from a desktop simulator I used for testing, not photos of the screen.
> The real Presto uses its own pixel font, so text looks slightly different. They use "Sam" as
> an example name.

## What it does

- **A countdown in sleeps:** "TAKE-OFF IN 13 SLEEPS", because children count sleeps, not days.
- **The North Pole fills up** over the last 10 days. The workshop lights come on, and elves,
  reindeer, the sleigh and a pile of presents arrive day by day until take-off.
- **Day and night scenery:** a sun and drifting clouds by day, a moon and twinkling stars at night.
  The trees are plain by day, and the big Christmas tree's lights twinkle after dark.
- **Visitors:** every so often an elf, or sometimes Santa himself, pops out of the workshop door,
  has a wander, and goes back in.
- **A note from Santa every day** for the last 10 days. Tap the envelope to read it. Write your own!
- **Christmas Eve:** a world map follows Santa west around the globe, with a presents counter and
  "ARRIVES IN UK" timer. Santa's route is simulated from the clock, and by default he reaches
  Birmingham, UK at **2am** while the child is asleep.
- **Christmas morning:** at wake-up time the screen comes on with a fanfare, shows a Nice List
  certificate with the child's name, then glowing footprints lead to a present labelled for them.
- **Bedroom friendly:**
  - The screen dims in the evening and switches off at bedtime.
  - A tap at night shows a calm, dim scene with the countdown for 20 seconds.
  - A soft "breathing" night light glows on the rear LEDs until midnight.
  - A faint red "Rudolph's nose" glow shows while Santa passes overhead.
  - In the day, the screen turns off after 30 minutes untouched, and a tap wakes it.
- **Sounds:** jingles, chimes and a fanfare on the built-in piezo.
- **Room lights (optional):** add a [Plasma 2350 W](https://shop.pimoroni.com/products/plasma-2350-w)
  with the LED Star Wire, and a **LIGHTS** button on the Presto lets you choose effects (twinkle,
  rainbow, rainbow spiral, Christmas, candy cane, snowfall, cosy fire, magic, night light), pick a colour, or change
  the brightness. At bedtime the room lights switch to a night light, and they turn off at midnight.
- **Optional extras**, off by default: a demo mode that plays the whole trip in 90 seconds, a
  catch-the-falling-stars game, and painted JPEG backgrounds (pretty but slow, see below).

## Installing

You need a Presto with Pimoroni's MicroPython firmware (it ships with it), a USB-C cable, and
[Thonny](https://thonny.org).

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it.
2. In the `presto` folder, copy `secrets_example.py` to `secrets.py` and put in your Wi-Fi name and
   password. Wi-Fi is only used to set the clock.
3. Open `main.py` and edit the **SETTINGS** block at the top: the child's name, the notes from Santa,
   bedtime, wake-up time and so on.
4. Plug in the Presto and open Thonny. Choose **Run → Configure interpreter → MicroPython
   (RP2040)**, pick the Presto's port, then press the red **Stop** button.
5. Turn on **View → Files**. On your computer side, go into the `presto` folder, select `main.py`,
   `secrets.py` and the `.jpg` files, right-click and choose **Upload to /**.
6. Press the reset button on the Presto (or unplug and replug). It starts `main.py` by itself.

### Room lights (optional)

1. Connect the LED Star Wire to the Plasma 2350 W's screw terminals (5V, DATA, GND).
   The Plasma needs Pimoroni's MicroPython **with Wi-Fi**. If Thonny shows
   `ImportError: no module named 'socket'`, install the latest `plasma_2350_w` firmware from
   [pimoroni/plasma releases](https://github.com/pimoroni/plasma/releases/latest): hold the BOOT
   button while plugging it in, then drag the `.uf2` file onto the drive that appears.
2. Copy `plasma/main.py` and the same `secrets.py` onto the Plasma (it also works on last year's
   Plasma Stick 2040 W) with Thonny, the same way as for
   the Presto. Open `plasma/main.py` first if you want to change any of its settings at the top.
3. Restart the Plasma. Thonny's shell prints its address, for example
   `Santa's Room Lights at http://192.168.1.50/`. You can open that address on a phone to control
   the lights too.
4. On the Presto, tap **LIGHTS**. It looks for the lights on your network by itself. If it says
   "Looking for the lights..." for more than a minute, put the Plasma's address into
   `ROOM_LIGHTS_IP` in the Presto's settings.

The button on the Plasma board also steps through the effects, and the lights remember their last
setting after a power cut. If you don't have the lights, set `ROOM_LIGHTS = False`.

![Room lights screen](screenshots/room-lights.png)

The pictures are optional. Only `certificate.jpg` is used with the default settings; the others are
only needed if you turn on `USE_PAINTED` or `CALM_PAINTED`.

## Settings

### On the Presto itself

Tap the title bar at the top of the screen (the candy-cane strip) **10 times quickly** to open a
settings page. There you can change bedtime, wake-up and dimming times, the screen-off timer,
sounds, the night light, the rear lights, the night-time overrides and more, with no computer
needed. **SAVE** keeps your changes (in `settings.json` on the Presto), and **RESET** goes back to the
values in `main.py`. Changes made on this page win over `main.py`, so if an edit to `main.py`
doesn't seem to take effect, open the page and tap RESET.

![Settings page](screenshots/settings.png)

### In main.py

Everything you might want to change is in one **SETTINGS** block at the top of `main.py`, with a
comment on every line. Times are hours on a 24-hour clock, so `21.5` is 9:30pm. The main ones:

| Setting | Default | What it does |
|---|---|---|
| `NAME` | `""` | Child's name for the notes, gift tag and certificate |
| `DAILY_NOTES`, `NOTE_LINES` | (examples) | Santa's daily notes and Christmas morning message |
| `HOME_NAME` | `"Birmingham"` | Where Santa is heading (a city in the route list) |
| `ARRIVE_UK_HOUR` | `2.0` | Local time he arrives on Christmas morning |
| `UTC_OFFSET_H` | `0` | Your time zone offset from UTC |
| `NIGHT_START`, `NIGHT_END` | `21.5`, `7.0` | Bedtime screen-off and morning wake-up |
| `DAY_SLEEP_MINUTES` | `30` | Screen turns off after this long untouched |
| `NIGHT_LIGHT`, `NIGHT_LIGHT_LEVEL` | `True`, `0.12` | Bedtime glow on the rear lights |
| `HALF_RES` | `True` | Draw at 240×240 and double it up (much faster) |
| `USE_PAINTED` | `False` | Painted JPEG scenery (pretty but about 2 fps) |
| `DEMO_BUTTON`, `STAR_GAME` | `False` | Optional demo mode and star-catching game |
| `NIGHT_BUTTONS` | `False` | Buttons (WORLD MAP, LIGHTS) still work in the night peek |
| `NIGHT_SOUNDS` | `False` | Chimes still play in the evening and at night |
| `NIGHT_SCREEN_LEVEL` | `0.15` | Screen brightness for the night peek |
| `SETTINGS_PAGE`, `SETTINGS_TAPS` | `True`, `10` | On-screen settings page and how many title-bar taps open it |
| `SOUND_ON` | `True` | Turn all sounds off |
| `ROOM_LIGHTS` | `True` | LIGHTS button for a Plasma 2350 W |
| `ROOM_LIGHTS_IP` | `""` | Plasma's address, if it isn't found automatically |
| `ROOM_LIGHTS_BEDTIME` | `True` | Room lights follow bedtime (night light, then off) |

## Known bugs and limitations

These are the things I'd most love help with. Tested on one Presto.

1. **The rear lights step and jerk instead of fading smoothly.** They're driven from a 20 ms
   `machine.Timer`, eased towards their target brightness, and caught up whenever the main loop
   polls touch. They're still jumpy, I think for two reasons:
   - the timer can't run while a long drawing call (a big fill, or `presto.update()`) is busy;
   - at night-light brightness each colour only uses a handful of its 256 steps, so each step shows.

   Ideas welcome: running the lights on the second core, gamma correction, temporal dithering, or a
   better way to drive them alongside the display.
2. **Low frame rate.** It's about 5 fps at full resolution, and noticeably faster with `HALF_RES`.
   On my Presto, the `tools/benchmark.py` timings were:
   - filling the whole 480×480 screen: about **45 ms**
   - `presto.update()`: about **23 ms**
   - 40 small circles: about 1 ms

   So large filled areas are the cost, and every frame redraws the sky, ground and cards. Only
   redrawing the parts that change would probably help a lot.
3. **Painted JPEG backgrounds are too slow to use.** Decoding a 480×480 JPEG takes about **343 ms**
   (dithering made no difference), which limits it to about 2–3 fps. 240×240 versions with
   `HALF_RES` were still too slow. They're off by default, apart from the Christmas morning
   certificate, which is a still picture. A way to decode once and reuse the image would bring
   them back.
4. **Touch can feel slow** because of the frame rate. Touch is polled several times per frame and
   taps are remembered, so they aren't lost, but they wait for the next frame.
5. **Christmas Eve and Christmas morning haven't happened on real hardware yet.** The flight, the
   2am arrival, the wake-up fanfare and the certificate have only been tested in a simulator.
6. **The clock can be a minute or two out.** It's set over Wi-Fi with NTP at start-up and then every
   6 hours.
7. **British Summer Time isn't automatic.** Set `UTC_OFFSET_H = 1` if you run it in summer.
8. **The "still picture" option looks like a freeze.** `QUIET_SECONDS > 0` holds the picture still
   when idle, to free up the processor for the lights, but people took it for a crash. It's off by
   default.
9. **Debug output:** with `HALF_RES = True`, every tap prints its position to the serial console.
10. **The room lights haven't been run on a real Plasma 2350 W yet.** The effects, web server and
    Presto controls were tested on a computer, talking to each other. Not yet checked on the real
    board:
    - the pin names (`plasma2040.DAT` and the button);
    - the Star Wire's colour order (the Star Wire turned out to be BGR; change `COLOR_ORDER` if red shows wrong);
    - whether the automatic search (a UDP broadcast) works on every home network.
11. **The Presto pauses briefly when you tap a light control,** for up to 1.5 seconds if the lights
    don't answer, while it sends the command.
12. **Santa's route is simplified:** a 19-city loop with his position simulated from the clock.

Fixed along the way: `Presto(ambient_light=True)` makes the firmware fight your own LED colours and
causes flashing, so it's `False` here.

## Contributing

Pull requests, issues and ideas are very welcome, especially fixes for the lights and the frame
rate. New scenes, sounds, translations or other routes would be lovely too. Please keep it gentle
and calm enough for a child's bedroom at night.

## Other files

- `tools/benchmark.py`: run it from Thonny to time JPEG decoding, screen fills and
  `presto.update()`, and to check touch positions.
- `tools/gen_village.py`, `gen_map.py`, `gen_cert.py`: the Python/Pillow scripts that painted the
  JPEG backgrounds. Run them on a computer to remake or restyle the pictures.

## Credits

Made by a dad for his son, with help from Claude (Anthropic's AI assistant) for the code and
artwork. Inspired by Google's Santa Tracker; it isn't affiliated with Google or Pimoroni.
MIT licence, see [LICENSE](LICENSE).
