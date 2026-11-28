#!/usr/bin/python3
"""Send a per-key color preset to the Genesis Thor 303 TKL (USB 331a:500e) on Linux.

Usage: keyboard.py PRESET.json
       keyboard.py effect NUMBER [BRIGHTNESS 0-4] [SPEED 0-4] [COLOR]
       (for Steady, effect 17, COLOR can also be any '#rrggbb')
       keyboard.py effects          list the built-in effects and colors

Protocol (HID feature reports of 8 bytes, learned from a USB capture of the vendor app):
  0a 06                        start
  0a 04 01                     begin upload
  0b PAGE k k k k k k          key table, 23 pages of 6 HID key codes (sent unchanged)
  0a 0a 13 BRIGHT 02 07        lighting mode 0x13 = Custom, brightness 0-4, speed
  0a 0c 00 SLOT RR GG BB       one per slot; SLOT is the position in the key table
  0a 03 01                     commit

A built-in effect uses the same start, begin, key table and commit, but instead of
Custom mode and the slot colors it sends one message:
  0a 0a MODE BRIGHT SPEED COLOR    mode 0x00-0x12, brightness and speed 0-4, color 0-7
Steady (mode 0x10) takes its color from a second message sent right after:
  0a 0b 00 04 RR GG BB
"""
import fcntl, glob, json, os, pathlib, sys, time

# key table pages exactly as the vendor app sends them (page number + 6 key codes)
PAGES = """
    010029003a3b3c 023d3e3f404142 03434400454647 04480000000000 05351e1f202122 0623242526272d
    072e002a494a4b 0853545556002b 09141a0815171c 0a180c12132f30 0b00314c4d4e5f 0c606157003904
    0d1607090a0b0d 0e0e0f33343200 0f280000005c5d 105e8500e1641d 111b0619051110 123637388700e5
    13005200595a5b 145800e0e3e200 15002c0000e6ac 166500e4000050 17514f62006300
""".split()

# order in which the vendor app sends the color slots
ORDER = bytes.fromhex("""
    01 03 04 05 06 07 08 09 0a 0b 0c 0d 0f 10 11 12 18 19 1a 1b 1c 1d 1e 1f 20 21 22 23 24 26 27
    28 29 2a 2b 2c 2d 2f 30 31 32 33 34 35 36 37 38 39 3a 3b 3d 3e 3f 40 41 42 43 44 46 47 48 49
    4a 4b 4c 4d 4e 4f 50 51 54 58 59 5a 5d 5f 60 61 62 63 64 65 66 67 68 6b 6d 6f 70 71 72 74 75
    76 79 7c 7d 7e 80 83 84 85 86 88 52 5e 69 5b 25 6c 00 17 2e 45 5c 73 89 b9 e9 91 78 e1
""")

# preset key name -> HID key code used in the key table
CODES = {name: int(code, 16) for name, code in (item.split("=") for item in """
    Esc=29 F1=3a F2=3b F3=3c F4=3d F5=3e F6=3f F7=40 F8=41 F9=42 F10=43 F11=44 F12=45
    PrtSc=46 ScrLk=47 Pause=48 Grave=35 1=1e 2=1f 3=20 4=21 5=22 6=23 7=24 8=25 9=26 0=27
    Minus=2d Equal=2e Backspace=2a Ins=49 Home=4a PgUp=4b Tab=2b Q=14 W=1a E=08 R=15 T=17
    Y=1c U=18 I=0c O=12 P=13 LBracket=2f RBracket=30 Del=4c End=4d PgDn=4e Caps=39 A=04
    S=16 D=07 F=09 G=0a H=0b J=0d K=0e L=0f Semicolon=33 Quote=34 Backslash=32 Enter=28
    LShift=e1 Z=1d X=1b C=06 V=19 B=05 N=11 M=10 Comma=36 Period=37 Slash=38 RShift=e5
    Up=52 LCtrl=e0 Win=e3 LAlt=e2 Space=2c RAlt=e6 Fn=ac Menu=65 RCtrl=e4 Left=50 Down=51
    Right=4f""".split())}

TABLE = b"".join(bytes.fromhex(page[2:]) for page in PAGES)
SLOTS = {name: TABLE.index(code) for name, code in CODES.items()}


# built-in effects, in the vendor app's order: the position is the mode number
EFFECTS = [
    "Prismo", "Breathing", "Wave left to right", "Flowers blossom", "Rainbow", "Wave 2",
    "Clockwise rotation", "Wave 3", "Response", "Counterclockwise rotation", "Snake", "Wave 4",
    "Tornado", "Neon", "Stars twinkling", "Single color response", "Steady", "Raindrops", "Wave 5",
]
# the position is the color number
EFFECT_COLORS = ["Red", "Green", "Blue", "Yellow", "Magenta", "Cyan", "White", "Rainbow"]
PRESET_RGB = ["#ff0000", "#00ff00", "#0000ff", "#ffff00", "#ff00ff", "#00ffff", "#ffffff"]
STEADY = 16
# the effects the vendor app lets you color; it sends rainbow (7) for all the others
COLOR_EFFECTS = {1, 2, 7, 10, 11, 12, 13, 14, 15, STEADY, 17}


def upload_start():
    yield bytes([0x0a, 0x06]), 1.0
    yield bytes([0x0a, 0x04, 0x01]), 0.2
    for page in PAGES:
        yield bytes([0x0b]) + bytes.fromhex(page), 0.06


def effect_messages(mode, brightness=4, speed=2, color=7):
    """color is 0-7; Steady also accepts "#rrggbb"."""
    if not (0 <= mode < len(EFFECTS) and 0 <= brightness <= 4 and 0 <= speed <= 4):
        raise ValueError("effect setting out of range")
    rgb = None
    if mode == STEADY:
        if isinstance(color, int):          # a preset number; rainbow has no single color, so white
            color = (PRESET_RGB + ["#ffffff"])[color]
        rgb = bytes.fromhex(color.lstrip("#"))
        if len(rgb) != 3:
            raise ValueError(f"bad color: {color}")
        color = 2                           # what the vendor app had here; the RGB message decides
    elif not (isinstance(color, int) and 0 <= color < len(EFFECT_COLORS)):
        raise ValueError("this effect only takes the preset colors")
    elif mode not in COLOR_EFFECTS:
        color = 7
    yield from upload_start()
    yield bytes([0x0a, 0x0a, mode, brightness, speed, color]), 0.3
    if rgb:
        yield bytes([0x0a, 0x0b, 0x00, 0x04]) + rgb, 0.4
    yield bytes([0x0a, 0x03, 0x01]), 0.1


def messages(preset, brightness=2):
    if not 0 <= brightness <= 4:
        raise ValueError("brightness must be 0-4")
    colors = {}
    for name, value in preset.items():
        rgb = bytes.fromhex(value.lstrip("#"))
        if name not in SLOTS or len(rgb) != 3:
            raise ValueError(f"bad preset entry: {name} = {value}")
        colors[SLOTS[name]] = rgb
    yield from upload_start()
    yield bytes([0x0a, 0x0a, 0x13, brightness, 0x02, 0x07]), 0.3
    for slot in ORDER:
        yield bytes([0x0a, 0x0c, 0x00, slot]) + colors.get(slot, bytes(3)), 0.025
    yield bytes([0x0a, 0x03, 0x01]), 0.1


def device():
    """The hidraw node of the keyboard's control interface (it has report IDs 0x0a and 0x0b)."""
    for node in glob.glob("/sys/class/hidraw/hidraw*"):
        info = pathlib.Path(node, "device")
        if "0000331A:0000500E" in (info / "uevent").read_text():
            descriptor = (info / "report_descriptor").read_bytes()
            if b"\x85\x0a" in descriptor and b"\x85\x0b" in descriptor:
                return "/dev/" + os.path.basename(node)
    raise OSError("keyboard not found (is it plugged in, and not handed to the virtual machine?)")


def send(preset, brightness=2):
    transmit(messages(preset, brightness))


def send_effect(mode, brightness=4, speed=2, color=7):
    transmit(effect_messages(mode, brightness, speed, color))


def transmit(sequence):
    todo = list(sequence)      # validate everything before touching the keyboard
    fd = os.open(device(), os.O_RDWR)
    try:
        for message, pause in todo:
            report = message.ljust(8, b"\0")
            # HIDIOCSFEATURE(len)
            fcntl.ioctl(fd, (3 << 30) | (len(report) << 16) | (ord("H") << 8) | 0x06, report)
            time.sleep(pause)
    finally:
        os.close(fd)


def main(args):
    if args == ["effects"]:
        for number, name in enumerate(EFFECTS, 1):
            print(f"{number:2}  {name}")
        print("colors:", ", ".join(name.lower() for name in EFFECT_COLORS))
    elif 2 <= len(args) <= 5 and args[0] == "effect":
        number, brightness, speed, color = args[1:] + ["4", "2", "rainbow"][len(args) - 2:]
        colors = [name.lower() for name in EFFECT_COLORS]
        color = color if color.startswith("#") else colors.index(color.lower())
        send_effect(int(number) - 1, int(brightness), int(speed), color)
        print("sent")
    elif len(args) == 1:
        send(json.loads(pathlib.Path(args[0]).read_text()))
        print("sent")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
