"""StrobeTuner concept case (build123d). Units: mm.

CONCEPT ONLY: every part size below is an estimate. Measure the real parts first.
Run:  uv run --python 3.13 --with build123d==0.13.0 --with pyvista==0.49.3 concept.py

Axes: +Y = front (LEDs), -Y = knob end, +Z = up (display), +X = USB side.
"""
import itertools
import os
import tempfile
from math import cos, radians, sin
from build123d import *

# ---- Case ----
HEAD_R, TAIL_R, TAIL_Y = 27.0, 13.0, -29.0
H, WALL, SPLIT = 18.0, 2.0, 9.0
TOP_IN = H - WALL
# ---- Parts (estimates) ----
BOARD_R, BOARD_Z, BOARD_T = 18.75, 11.0, 1.6      # all-in-one display board
GLASS_R, VIEW_R = 18.0, 16.5
BAT = (30, 35, 5.2); BAT_Y = -5.0                 # about 500 mAh LiPo
ENC = (12, 13, 7.0); ENC_Y = -28.0; KNOB_R = 5.5; KNOB_H = 7.0                 # EC11-type encoder
LED_X, LED_Z, LED_TILT = 3.1, 5.8, 15.0           # two 5 mm LEDs, same colour, side by side (rims 0.4 mm apart), tilted down
USB_OPEN = (13.0, 7.0); USB_Z = 9.4               # lets the cable plug enter the wall
BOSSES = [(20.4, 9.5), (-20.4, 9.5), (0, -37.8)]
POSTS = [(10.5, 14.4), (-10.5, 14.4), (16.6, -6.0), (-16.6, -6.0)]
BOT = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(x, y, z0, z1, r):
    return Pos(x, y, z0) * Cylinder(r, z1 - z0, align=BOT)


def outline(inset=0.0):
    with BuildSketch() as s:
        with BuildLine():
            CenterArc((0, 0), HEAD_R - inset, 0, 360)
            CenterArc((0, TAIL_Y), TAIL_R - inset, 0, 360)
        make_hull()
    return s.sketch


def prism(inset, z0, z1):
    return Pos(0, 0, z0) * extrude(outline(inset), z1 - z0)


def led_at(x, r, flange_r, front):
    """LED along its own axis, front face at the case wall, tilted down."""
    tip_y = (HEAD_R**2 - x**2) ** 0.5
    body = Pos(0, 0, -8.6) * Cylinder(r, 8.6 + front, align=BOT)
    body += Pos(0, 0, -8.6) * Cylinder(flange_r, 1.0, align=BOT)
    return Pos(x, tip_y - 0.8, LED_Z) * Rot(-(90 + LED_TILT), 0, 0) * body


def build():
    solid = extrude(outline(), H)
    solid = fillet(solid.edges().group_by(Axis.Z)[-1], 3.0)
    solid = fillet(solid.edges().group_by(Axis.Z)[0], 1.6)
    shell = solid - prism(WALL, WALL, TOP_IN)
    half = Pos(0, 0, SPLIT) * Box(200, 200, 100, align=BOT)
    base, top = shell - half, shell & half
    inner = prism(WALL, WALL, TOP_IN)

    # base: screw bosses and board posts
    for x, y in BOSSES:
        base += cyl(x, y, WALL - 0.5, SPLIT, 2.5) & prism(WALL - 0.5, 0, H)
        base -= cyl(x, y, -1, SPLIT + 1, 1.15)      # M2 clearance
        base -= cyl(x, y, -1, 1.6, 2.1)             # screw head
    for x, y in POSTS:
        base += cyl(x, y, WALL - 0.5, BOARD_Z, 1.2)
    # battery corner stops
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        cx, cy = sx * 15.2, BAT_Y + sy * 17.7
        c = Pos(cx + sx * 0.6, cy - sy * 1.5, WALL - 0.5) * Box(1.2, 4.2, 2.5, align=BOT)
        base += c & inner.fuse(prism(WALL, 1, WALL))

    # top: bosses, ring that centres the board, lip
    for x, y in BOSSES:
        top += cyl(x, y, SPLIT, TOP_IN + 0.5, 2.5) & prism(WALL - 0.5, 0, H)
    top += cyl(0, 0, 12.0, TOP_IN + 0.5, BOARD_R + 1.4) - cyl(0, 0, 11, TOP_IN + 1, BOARD_R + 0.25)
    lip = prism(WALL + 0.15, SPLIT - 1.5, SPLIT + 1) - prism(WALL + 1.1, SPLIT - 2, SPLIT + 2)
    lip += prism(WALL - 0.5, SPLIT, SPLIT + 1) - prism(WALL + 1.1, SPLIT - 2, SPLIT + 2)
    for x, y in BOSSES:
        lip -= cyl(x, y, SPLIT - 2, SPLIT, 2.8)
    for s in (-1, 1):
        lip -= led_at(s * LED_X, 2.9, 3.3, 3)
    top += lip
    for x, y in BOSSES:
        top -= cyl(x, y, SPLIT - 0.1, TOP_IN - 0.5, 0.85)   # M2 self-tapping pilot
    top -= cyl(0, 0, TOP_IN - 1, H + 1, VIEW_R)
    top -= Pos(0, 0, H - 1.5) * Cone(VIEW_R, VIEW_R + 1.6, 1.6, align=BOT)
    top -= cyl(0, ENC_Y, TOP_IN - 1, H + 1, 3.6)           # M7 bush

    usb = Pos(18.6, 0, USB_Z) * Rot(0, 90, 0) * extrude(
        RectangleRounded(USB_OPEN[1], USB_OPEN[0], 3.0), 14)
    base -= usb
    top -= usb
    for s in (-1, 1):
        hole = led_at(s * LED_X, 2.6, 2.6, 6)
        base -= hole
        top -= hole

    parts = {
        "board": cyl(0, 0, BOARD_Z, BOARD_Z + BOARD_T, BOARD_R),
        "display": cyl(0, 0, BOARD_Z + BOARD_T, TOP_IN - 0.1, GLASS_R),
        "usb": Pos(15.6, 0, BOARD_Z - 3.2) * Box(7.4, 9, 3.2, align=BOT),
        "battery": Pos(0, BAT_Y, WALL + 0.1) * Box(*BAT, align=BOT),
        "encoder": Pos(0, ENC_Y, TOP_IN - ENC[2]) * Box(*ENC, align=BOT)
        + cyl(0, ENC_Y, TOP_IN - 0.1, H + 3, 3.4),
        "knob": fillet(cyl(0, ENC_Y, H + 1, H + 1 + KNOB_H, KNOB_R).edges().group_by(Axis.Z)[-1], 1.2)
        - cyl(0, ENC_Y, H, H + 3.2, 4.2),
        "led_1": led_at(-LED_X, 2.5, 2.9, 0),
        "led_2": led_at(LED_X, 2.5, 2.9, 0),
    }
    return base, top, parts


def vol(a, b):
    r = a & b
    if r is None:
        return 0.0
    return r.volume if hasattr(r, "volume") else sum(s.volume for s in r)


def check(base, top, parts):
    ok = True
    allp = {"base": base, "top": top, **parts}
    for n, p in (("base", base), ("top", top)):
        print(f"{n}: valid={p.is_valid} solids={len(p.solids())} volume={p.volume/1000:.1f} cm3")
        ok &= p.is_valid and len(p.solids()) == 1
    for (a, pa), (b, pb) in itertools.combinations(allp.items(), 2):
        v = vol(pa, pb)
        if v > 0.05:
            print(f"OVERLAP {a} / {b}: {v:.2f} mm3"); ok = False
    # access: cable plug and the two light beams must leave the case freely,
    # and each board post must keep its full height
    access = {"usb plug": Pos(19.4, -5.75, USB_Z - 3.2) * Box(20, 11.5, 6.4, align=(Align.MIN, Align.MIN, Align.MIN))}
    access["usb plug"] = fillet(access["usb plug"].edges().filter_by(Axis.X), 3.0)
    for s in (-1, 1):
        access[f"beam {s:+d}"] = led_at(s * LED_X, 2.4, 2.4, 30)
    for n, p in access.items():
        v = vol(base, p) + vol(top, p)
        if v > 0.05:
            print(f"BLOCKED {n}: {v:.2f} mm3"); ok = False
    for x, y in POSTS:
        c = cyl(x, y, WALL, BOARD_Z, 1.2)
        if c.volume - vol(base, c) > 0.05:
            print(f"DAMAGED post at {x},{y}"); ok = False
    for n, p in (("base", base), ("top", top)):
        bb = p.bounding_box().size
        print(f"{n}: {bb.X:.1f} x {bb.Y:.1f} x {bb.Z:.1f}")
    print("CHECK", "PASS" if ok else "FAIL")
    return ok


def render(base, top, parts, out):
    import pyvista as pv
    tmp = tempfile.mkdtemp()
    def mesh(n, p):
        f = os.path.join(tmp, n + ".stl"); export_stl(p, f, 0.03, 0.15); return pv.read(f)
    m = {n: mesh(n, p) for n, p in {"base": base, "top": top, **parts}.items()}
    col = dict(base="#4b525c", top="#c9ced6", board="#1f5f3a", display="#101418", usb="#aab0b8",
               battery="#d9b44a", encoder="#8a8f98", knob="#2a2e35", led_1="#e5342b", led_2="#e5342b")
    lift = dict(base=-22, battery=-10, led_1=-4, led_2=-4, usb=8, board=8, display=20, encoder=16, top=36, knob=46)
    pl = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(1800, 1400), border=False)
    views = [("Top / front", (75, 130, 120), False), ("Knob end / USB side", (170, -50, 60), False),
             ("Underside", (60, 110, -130), False), ("Exploded", (190, 150, 90), True)]
    for k, (name, pos, ex) in enumerate(views):
        pl.subplot(k // 2, k % 2); pl.set_background("white")
        for n, me in m.items():
            q = me.translate((0, 0, lift[n] if ex else 0), inplace=False)
            pl.add_mesh(q, color=col[n], smooth_shading=True, split_sharp_edges=True, specular=0.25)
        pl.add_text(name, font_size=13, color="black")
        pl.camera_position = [pos, (0, -8, 14 if ex else 10), (0, 0, 1)]
        pl.reset_camera(); pl.camera.zoom(1.05 if ex else 1.25)
    pl.screenshot(out); pl.close()


if __name__ == "__main__":
    base, top, parts = build()
    ok = check(base, top, parts)
    export_stl(base, "concept-base.stl"); export_stl(top, "concept-top.stl")
    for n, p in {"base": base, "top": top, **parts}.items():
        p.label = n
    export_step(Compound(label="strobetuner-concept", children=[base, top, *parts.values()]), "concept.step")
    render(base, top, parts, "concept.png")
    raise SystemExit(0 if ok else 1)
