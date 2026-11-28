# Thor 303 TKL Studio

Per-key lighting for the **Genesis Thor 303 TKL** keyboard on Linux. Paint each key, import a picture, or choose one of the keyboard's built-in effects, without Windows or the vendor software.

> **Unofficial project.** Not made, endorsed or supported by Genesis. The protocol was worked out by watching the USB traffic of the official app, and sending commands to your keyboard is **at your own risk**.

## Supported hardware

Tested on one Genesis Thor 303 TKL with USB ID `331a:500e`, with the 87-key layout that has the tall Enter key. Other models, revisions and layouts are untested. Check yours with:

```sh
lsusb | grep -i 331a
```

## Requirements

- Linux
- Python 3
- PyQt6, for the designer only (`keyboard.py` uses just the standard library)

| Distribution | Package |
|---|---|
| Arch / CachyOS | `python-pyqt6` |
| Debian / Ubuntu | `python3-pyqt6` |
| Fedora | `python3-pyqt6` |

The scripts start with `/usr/bin/python3`, so they use your distribution's Python and its packages.

## Install

Get the code, then give your user access to the keyboard with the included udev rule:

```sh
git clone https://github.com/DanFormerly/Genesis-Thor-303-TKL-Linux
cd Genesis-Thor-303-TKL-Linux
sudo cp 70-thor303.rules /etc/udev/rules.d/
sudo udevadm control --reload
```

Unplug the keyboard and plug it back in.

## Use

```sh
./designer.py                    # empty design
./designer.py examples/tux.json  # open a design
```

The **Design** tab:

| Action | How |
|---|---|
| Paint | **Paint** tool: left click or drag; right click erases |
| Turn keys off | **Erase** tool |
| Pick a color from a key | **Pick** tool, or middle click |
| Select keys | **Select** tool: click or drag, Ctrl or Shift click to add, Esc to clear |
| Brightness of one key | Scroll the mouse wheel over it |
| Brightness of several keys | Select them and move the **Brightness** slider |
| Brightness of the whole design | **Whole keyboard** slider, applied when sending |
| Keep a color | **Save color** (right click a saved color to remove it) |
| Use a picture | **Import picture** (PNG, JPG, BMP, WebP) |
| Move the design | The arrow buttons |
| Send | **Send to keyboard** (Ctrl+Return), takes about 6 seconds |

Changing the color of a dimmed key keeps its brightness (unless the new color is itself a dark one).

The **Preview** tab shows how your design or the selected effect will look, and the **Effects** tab has a preview too. Only Response, Single color response, Steady and Raindrops are previewed. Keys you type light up while the window is focused; nothing is recorded. The effect animations on screen are approximations.

A key's brightness is stored as the brightness of its color. How finely the keyboard's LEDs show dim levels may differ from the screen.

To send a saved design without opening the designer:

```sh
./keyboard.py examples/tux.json
```

### Built-in effects

On the **Effects** tab, choose an effect, set brightness, speed and color, then press **Apply effect**. Settings an effect cannot use are grayed out. To get your own design back, send it again. **Steady** has a full color picker; some other effects take one of eight preset colors, and the rest are always rainbow.

From the terminal:

```sh
./keyboard.py effects                 # list effects and colors
./keyboard.py effect 5                # Rainbow with default settings
./keyboard.py effect 18 4 4 rainbow   # effect, brightness 0-4, speed 0-4, color
./keyboard.py effect 17 4 2 '#00ffff' # Steady in any color
```

### Design files

A design is a JSON file that maps key names to colors, for example `{"Q": "#ff0000", "W": "#00ff00"}`. Keys that are missing or `#000000` are off.

## Limitations

- **No custom animations.** Your own designs are static, and the animations are the ones built into the firmware. No way to upload custom animations has been found.
- **Colors are approximate.** The keyboard's LEDs do not match the screen well; white and blue can look violet.
- Sending a design replaces the one stored in the keyboard's Custom lighting mode. It stays there after unplugging.
- The design is most likely written to the keyboard's flash memory, so do not send in a loop.

## Protocol

Everything needed to write your own tool. It was worked out from USB captures of the official Windows app and a look at its code; anything marked *assumed* or *unknown* has not been verified.

### Talking to the keyboard

| | |
|---|---|
| USB ID | `331a:500e` |
| Interface | 1 (the second HID interface) |
| Transfer | HID **feature reports**, host to keyboard (`SET_REPORT`) |
| Report size | 8 bytes: report ID + 7 data bytes, unused bytes are `00` |
| Report IDs | `0a` (commands), `0b` (key table pages) |
| Replies | None are needed; the app's captures contain no reads |

As a raw USB control transfer (for libusb and the like): `bmRequestType 0x21`, `bRequest 0x09`, `wValue 0x030a` or `0x030b` (feature report + ID), `wIndex 1`, `wLength 8`.

On Linux, open the interface's `/dev/hidrawN` and use the `HIDIOCSFEATURE(8)` ioctl, number `0xC0084806`. The number `N` changes between boots. The right node has `0000331A:0000500E` in `/sys/class/hidraw/hidrawN/device/uevent`, and its `report_descriptor` contains the bytes `85 0a` and `85 0b`.

On other systems, any library that can send feature reports (such as hidapi) should work; only Linux has been tested.

### Commands

| Bytes (then zeros) | Meaning | Pause after |
|---|---|---|
| `0a 06` | Start | 1000 ms |
| `0a 04 01` | Begin key table | 200 ms |
| `0b PP k1 k2 k3 k4 k5 k6` | Key table page `PP` = `01`-`17` | 60 ms |
| `0a 0a MODE BR SP CO` | Lighting mode, brightness, speed, color | 300 ms |
| `0a 0b 00 04 RR GG BB` | Color for the Steady effect (the meaning of `00 04` is unknown; it is constant in the app) | 400 ms |
| `0a 0c 00 SS RR GG BB` | Custom color of slot `SS` | 25 ms |
| `0a 03 01` | Commit | 100 ms |

The pauses are the ones `keyboard.py` uses, close to the app's own timing. Shorter ones have not been tried.

### Sequences

**Per-key design** (149 reports, about 6 seconds):

1. `0a 06`
2. `0a 04 01`
3. the 23 key table pages
4. `0a 0a 13 BR 02 07` (mode `13` = Custom)
5. 122 times `0a 0c 00 SS RR GG BB`, one for every slot in the send order
6. `0a 03 01`

**Built-in effect** (27 reports):

1. `0a 06`
2. `0a 04 01`
3. the 23 key table pages
4. `0a 0a MODE BR SP CO`
5. `0a 03 01`

**Steady** is a built-in effect with one extra report after step 4: `0a 0b 00 04 RR GG BB`. Without it the test keyboard showed white.

Example, the interesting reports for some common cases (each followed by commit):

| Goal | Reports |
|---|---|
| Custom design at full brightness | `0a 0a 13 04 02 07`, then the `0a 0c` reports |
| Make the Q key red in that design | `0a 0c 00 30 ff 00 00` |
| Rainbow effect, brightness 4, speed 2 | `0a 0a 04 04 02 07` |
| Breathing in cyan | `0a 0a 01 04 02 05` |
| Steady in orange | `0a 0a 10 04 02 02`, then `0a 0b 00 04 ff 7f 00` |

### Brightness, speed and color

- **Brightness** `BR` is `00` to `04`, for the whole keyboard. It is the fourth byte of the `0a 0a` report, for designs and effects alike.
- **Speed** `SP` is `00` (the app's lowest) to `04`. Custom mode sends `02`.
- **Custom and Steady colors** are plain 8-bit red, green, blue.
- **Per-key brightness** has no command of its own. Scale the key's color: for a level of `p` percent, multiply each channel so that the largest one becomes `255 * p / 100`. For example orange `ff 7f 00` at 40 % is `66 33 00`.
- **Off** is `00 00 00`. Send it for unused slots too.

### Effect modes

| Mode | `effect` number | Name | Color byte |
|---|---|---|---|
| `00` | 1 | Prismo | always `07` |
| `01` | 2 | Breathing | 0-7 |
| `02` | 3 | Wave left to right | 0-7 |
| `03` | 4 | Flowers blossom | always `07` |
| `04` | 5 | Rainbow | always `07` |
| `05` | 6 | Wave 2 | always `07` |
| `06` | 7 | Clockwise rotation | always `07` |
| `07` | 8 | Wave 3 | 0-7 |
| `08` | 9 | Response | always `07` |
| `09` | 10 | Counterclockwise rotation | always `07` |
| `0a` | 11 | Snake | 0-7 |
| `0b` | 12 | Wave 4 | 0-7 |
| `0c` | 13 | Tornado | 0-7 |
| `0d` | 14 | Neon | 0-7 |
| `0e` | 15 | Stars twinkling | 0-7 |
| `0f` | 16 | Single color response | 0-7 |
| `10` | 17 | Steady | RGB message (below) |
| `11` | 18 | Raindrops | 0-7 |
| `12` | 19 | Wave 5 | always `07` |

The color byte of the preset colors:

| Byte | Color | RGB |
|---|---|---|
| `00` | Red | `#ff0000` |
| `01` | Green | `#00ff00` |
| `02` | Blue | `#0000ff` |
| `03` | Yellow | `#ffff00` |
| `04` | Magenta | `#ff00ff` |
| `05` | Cyan | `#00ffff` |
| `06` | White | `#ffffff` |
| `07` | Rainbow | cycles |

For Steady the app's color byte was `02` and the RGB report decided the color.

### Key table

Each upload starts by sending these 23 pages. Written here without the `0b` report ID: the first byte of each group is the page number, the other six are HID key codes. (`ac`, used for Fn, is not a standard code.)

```
010029003a3b3c 023d3e3f404142 03434400454647 04480000000000
05351e1f202122 0623242526272d 072e002a494a4b 0853545556002b
09141a0815171c 0a180c12132f30 0b00314c4d4e5f 0c606157003904
0d1607090a0b0d 0e0e0f33343200 0f280000005c5d 105e8500e1641d
111b0619051110 123637388700e5 13005200595a5b 145800e0e3e200
15002c0000e6ac 166500e4000050 17514f62006300
```

This looks like the keyboard's key assignment table (*assumed*), so sending it would also put back default key assignments if you had remapped keys with the vendor app. Send it unchanged.

### Slots

A key's **slot** is the position of its code in the table: join the six codes of all pages into 138 bytes and count from 0. `Esc` (`29`) is the second byte of page 1, so its slot is `01`.

| Key | Slot | Code | Key | Slot | Code | Key | Slot | Code |
|---|---|---|---|---|---|---|---|---|
| Esc | `01` | `29` | Backspace | `26` | `2a` | L | `4f` | `0f` |
| F1 | `03` | `3a` | Ins | `27` | `49` | Semicolon | `50` | `33` |
| F2 | `04` | `3b` | Home | `28` | `4a` | Quote | `51` | `34` |
| F3 | `05` | `3c` | PgUp | `29` | `4b` | Backslash | `52` | `32` |
| F4 | `06` | `3d` | Tab | `2f` | `2b` | Enter | `54` | `28` |
| F5 | `07` | `3e` | Q | `30` | `14` | LShift | `5d` | `e1` |
| F6 | `08` | `3f` | W | `31` | `1a` | Z | `5f` | `1d` |
| F7 | `09` | `40` | E | `32` | `08` | X | `60` | `1b` |
| F8 | `0a` | `41` | R | `33` | `15` | C | `61` | `06` |
| F9 | `0b` | `42` | T | `34` | `17` | V | `62` | `19` |
| F10 | `0c` | `43` | Y | `35` | `1c` | B | `63` | `05` |
| F11 | `0d` | `44` | U | `36` | `18` | N | `64` | `11` |
| F12 | `0f` | `45` | I | `37` | `0c` | M | `65` | `10` |
| PrtSc | `10` | `46` | O | `38` | `12` | Comma | `66` | `36` |
| ScrLk | `11` | `47` | P | `39` | `13` | Period | `67` | `37` |
| Pause | `12` | `48` | LBracket | `3a` | `2f` | Slash | `68` | `38` |
| Grave | `18` | `35` | RBracket | `3b` | `30` | RShift | `6b` | `e5` |
| 1 | `19` | `1e` | Del | `3e` | `4c` | Up | `6d` | `52` |
| 2 | `1a` | `1f` | End | `3f` | `4d` | LCtrl | `74` | `e0` |
| 3 | `1b` | `20` | PgDn | `40` | `4e` | Win | `75` | `e3` |
| 4 | `1c` | `21` | Caps | `46` | `39` | LAlt | `76` | `e2` |
| 5 | `1d` | `22` | A | `47` | `04` | Space | `79` | `2c` |
| 6 | `1e` | `23` | S | `48` | `16` | RAlt | `7c` | `e6` |
| 7 | `1f` | `24` | D | `49` | `07` | Fn | `7d` | `ac` |
| 8 | `20` | `25` | F | `4a` | `09` | Menu | `7e` | `65` |
| 9 | `21` | `26` | G | `4b` | `0a` | RCtrl | `80` | `e4` |
| 0 | `22` | `27` | H | `4c` | `0b` | Left | `83` | `50` |
| Minus | `23` | `2d` | J | `4d` | `0d` | Down | `84` | `51` |
| Equal | `24` | `2e` | K | `4e` | `0e` | Right | `85` | `4f` |

Key names are the ones used in design files. The tall Enter key is one key.

### Send order

The app sends the 122 color reports in this order, and so does `keyboard.py`. Whether the order matters, or whether slots can be left out, is unknown.

```
01 03 04 05 06 07 08 09 0a 0b 0c 0d 0f 10 11 12
18 19 1a 1b 1c 1d 1e 1f 20 21 22 23 24 26 27 28
29 2a 2b 2c 2d 2f 30 31 32 33 34 35 36 37 38 39
3a 3b 3d 3e 3f 40 41 42 43 44 46 47 48 49 4a 4b
4c 4d 4e 4f 50 51 54 58 59 5a 5d 5f 60 61 62 63
64 65 66 67 68 6b 6d 6f 70 71 72 74 75 76 79 7c
7d 7e 80 83 84 85 86 88 52 5e 69 5b 25 6c 00 17
2e 45 5c 73 89 b9 e9 91 78 e1
```

### A complete script

This needs nothing from this repository. It lights W, A, S and D red.

```python
#!/usr/bin/env python3
import fcntl, os, time

NODE = "/dev/hidraw1"          # change to your keyboard's node, see "Talking to the keyboard"
PAGES = """
    010029003a3b3c 023d3e3f404142 03434400454647 04480000000000
    05351e1f202122 0623242526272d 072e002a494a4b 0853545556002b
    09141a0815171c 0a180c12132f30 0b00314c4d4e5f 0c606157003904
    0d1607090a0b0d 0e0e0f33343200 0f280000005c5d 105e8500e1641d
    111b0619051110 123637388700e5 13005200595a5b 145800e0e3e200
    15002c0000e6ac 166500e4000050 17514f62006300
""".split()
ORDER = bytes.fromhex("""
    01 03 04 05 06 07 08 09 0a 0b 0c 0d 0f 10 11 12
    18 19 1a 1b 1c 1d 1e 1f 20 21 22 23 24 26 27 28
    29 2a 2b 2c 2d 2f 30 31 32 33 34 35 36 37 38 39
    3a 3b 3d 3e 3f 40 41 42 43 44 46 47 48 49 4a 4b
    4c 4d 4e 4f 50 51 54 58 59 5a 5d 5f 60 61 62 63
    64 65 66 67 68 6b 6d 6f 70 71 72 74 75 76 79 7c
    7d 7e 80 83 84 85 86 88 52 5e 69 5b 25 6c 00 17
    2e 45 5c 73 89 b9 e9 91 78 e1
""")
COLORS = {0x31: "ff0000", 0x47: "ff0000", 0x48: "ff0000", 0x49: "ff0000"}   # slot: RRGGBB
BRIGHTNESS = 4                 # 0-4

fd = os.open(NODE, os.O_RDWR)

def report(hex_bytes, pause):
    data = bytes.fromhex(hex_bytes).ljust(8, b"\0")
    fcntl.ioctl(fd, 0xC0084806, data)       # HIDIOCSFEATURE(8)
    time.sleep(pause)

report("0a06", 1.0)
report("0a0401", 0.2)
for page in PAGES:
    report("0b" + page, 0.06)
report(f"0a0a13{BRIGHTNESS:02x}0207", 0.3)
for slot in ORDER:
    report(f"0a0c00{slot:02x}" + COLORS.get(slot, "000000"), 0.025)
report("0a0301", 0.1)
os.close(fd)
```

### Using `keyboard.py` as a library

```python
import keyboard

keyboard.send({"W": "#ff0000", "A": "#ff0000"}, brightness=4)   # other keys are off
keyboard.send_effect(4)                                         # mode number: Rainbow
keyboard.send_effect(16, brightness=3, color="#ff7f00")         # Steady in orange
```

`keyboard.messages(...)` and `keyboard.effect_messages(...)` return the reports and pauses without sending anything, which is handy for checking your own code against it.

### Safety

- **Always send a whole sequence, from start to commit.** Sending `0a 0c` color reports on their own left the test keyboard dark, even after replugging, until a normal full upload restored it. A likely explanation is that colors go straight to flash and `0a 06` erases it (*assumed*).
- Do not send in a loop; uploads are probably written to flash memory, which wears out.
- If your lights stop working, send a design again. The keyboard's manual also lists a factory reset (hold Fn+Esc for 5 seconds).
- Do not try unknown commands unless you accept the risk of breaking the keyboard.

### Not figured out

- The app's code also contains `0a 05 01` (followed by `0c` reports, perhaps macros), `0a 0b` outside Steady's use, and `0a 0f`. They are not used here.
- No way to upload your own animations, or to change colors without a full upload, was found.

## How it was worked out

You can repeat this for other settings or another keyboard.

1. Run the official app in a Windows virtual machine (VirtualBox with an xHCI USB controller here) and hand the keyboard to it with USB passthrough.
2. Record on the Linux host while clicking one thing at a time in the app:

   ```sh
   sudo modprobe usbmon
   lsusb | grep 331a                      # note the bus number, e.g. 005
   sudo tshark -i usbmon5 -w capture.pcapng
   ```

3. List the feature reports (time, `wValue`, bytes):

   ```sh
   tshark -r capture.pcapng -Y 'usbhid.setup.wValue' -T fields \
       -e frame.time_relative -e usbhid.setup.wValue -e usb.data_fragment
   ```

4. Change one setting per step (only brightness, then only speed, then the effect) so that each byte can be matched to what you clicked.
5. Where a capture is ambiguous, check the app's code in a disassembler such as Ghidra. That showed which effects accept a color and how Steady's color is sent.

A capture of the keyboard also records what you type on it, so do not publish captures.

The reports `keyboard.py` produces for a design and for all 19 effects match the recorded ones byte for byte.

## Files

| File | Purpose |
|---|---|
| `designer.py` | The designer |
| `keyboard.py` | Sends a design or effect to the keyboard |
| `preview.py` | On-screen approximations of the effects |
| `layout.py` | Key positions and sizes |
| `70-thor303.rules` | udev rule for access without root |
| `examples/tux.json` | Tux, ready to send |

## License

[MIT](LICENSE). The license covers this project's code only. "Genesis" and "Thor" belong to their owners and are used here only to say which keyboard this works with. No vendor software is included.
