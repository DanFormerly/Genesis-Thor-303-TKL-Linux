#!/usr/bin/env python3
"""Genesis Thor 303 TKL key layout. Units: 1u = one standard key pitch."""
import subprocess, pathlib

U, G, M = 100, 4, 50          # pixels per unit, half-gap between keys, margin
NAV = 15.1                    # left edge of the navigation cluster
Y = [0, 1.25, 2.25, 3.25, 4.25, 5.25]
keys = []                     # (name, x, y, width)

def row(y, x, spec):
    for item in spec.split():
        name, _, w = item.partition(":")
        w = float(w or 1)
        keys.append((name, x, y, w))
        x += w

row(Y[0], 0, "Esc"); row(Y[0], 2, "F1 F2 F3 F4"); row(Y[0], 6.5, "F5 F6 F7 F8")
row(Y[0], 11, "F9 F10 F11 F12"); row(Y[0], NAV, "PrtSc ScrLk Pause")
row(Y[1], 0, "Grave 1 2 3 4 5 6 7 8 9 0 Minus Equal Backspace:2")
row(Y[1], NAV, "Ins Home PgUp")
row(Y[2], 0, "Tab:1.5 Q W E R T Y U I O P LBracket RBracket")
row(Y[2], NAV, "Del End PgDn")
row(Y[3], 0, "Caps:1.75 A S D F G H J K L Semicolon Quote Backslash")
row(Y[4], 0, "LShift:2.25 Z X C V B N M Comma Period Slash RShift:2.75")
row(Y[4], NAV + 1, "Up")
row(Y[5], 0, "LCtrl:1.25 Win:1.25 LAlt:1.25 Space:6.25 RAlt:1.25 Fn:1.25 Menu:1.25 RCtrl:1.25")
row(Y[5], NAV, "Left Down Right")
assert len(keys) + 1 == 87    # + Enter

W, H = round((NAV + 3) * U) + 2 * M, round(6.25 * U) + 2 * M
px = lambda u: M + u * U
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">',
       '<rect width="100%" height="100%" fill="#000"/>', '<g fill="#fff">']
for name, x, y, w in keys:
    svg.append(f'<rect id="{name}" x="{px(x)+G}" y="{px(y)+G}" width="{w*U-2*G}" height="{U-2*G}"/>')
# tall L-shaped Enter: 1.5u wide on top, 1.25u wide below
svg.append(f'<path id="Enter" d="M{px(13.5)+G},{px(Y[2])+G} H{px(15)-G} V{px(Y[4])-G} '
           f'H{px(13.75)+G} V{px(Y[3])-G} H{px(13.5)+G} Z"/>')
svg.append('</g></svg>')

if __name__ == "__main__":
    here = pathlib.Path(__file__).parent
    (here / "layout.svg").write_text("\n".join(svg))
    out = here / "thor303-tkl-layout.png"
    subprocess.run(["rsvg-convert", str(here / "layout.svg"), "-o", str(out)], check=True)
    print(out, W, H, len(keys) + 1, "keys")
