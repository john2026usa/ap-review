#!/usr/bin/env python3
# Draws the follicle-migration GIF shown as the "Migration" tab of the ovarian-cycle-follicles widget.
# Run from ap-review: python3 tools/anim/make_follicle_gif.py
# Writes img/anim/ovarian-follicle-migration.gif (800x460 px; the SVG shows it at 400x230 units).
# Sequence (one 8 s loop): follicle born in the outer cortex -> moves deeper while growing ->
# enlarges (antrum) -> moves back up, bulging the ovary surface -> ovulation (oocyte released).
import math, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'img', 'anim', 'ovarian-follicle-migration.gif'))
W, H = 400, 230              # logical units = SVG viewBox units
SS = 4                       # supersampling for smooth edges
OUT_SCALE = 2                # output pixels per logical unit
FPS, DUR = 12, 8.0
Y0, YC, YB = 60, 160, 218    # ovary surface, cortex/medulla boundary, ovary bottom
FX = 180                     # follicle x-position

COL = dict(bg=(255, 255, 255), cortex=(247, 220, 180), medulla=(238, 226, 214), edge=(160, 82, 45),
           gran=(232, 160, 70), wall=(200, 120, 30), antrum=(186, 222, 250), ooc=(150, 80, 20), text=(60, 60, 60))

def ease(u): return u * u * (3 - 2 * u)
def prog(t, a, b): return min(1.0, max(0.0, (t - a) / (b - a)))
def lerp(a, b, u): return a + (b - a) * u

def state(t):
    """(follicle centre y, follicle radius, antrum 0-1, (ovum y, ovum r) or None, stage label)"""
    if t < 1.2:
        u = ease(prog(t, 0, 1.2));   return 80, lerp(0, 7, u), 0, None, 'Primordial'
    if t < 3.4:
        u = ease(prog(t, 1.2, 3.4)); return lerp(80, 118, u), lerp(7, 16, u), 0, None, 'Growing follicle'
    if t < 5.2:
        u = ease(prog(t, 3.4, 5.2)); return 118, lerp(16, 30, u), u, None, 'Mature follicle'
    if t < 6.6:
        u = ease(prog(t, 5.2, 6.6)); return lerp(118, 72, u), 30, 1, None, 'Moving to surface'
    p = prog(t, 6.6, 7.9)
    ovum = (lerp(72, 18, ease(p)), 5 * (1 - 0.4 * p) * (1 - prog(t, 7.6, 8.0)))
    return 72, lerp(30, 0, ease(prog(t, 6.6, 7.4))), 1, ovum, 'Ovulation'

def surface_y(x, cy, r):
    """Ovary surface: pushed up under the follicle when its top is above the resting surface."""
    h = max(0.0, Y0 - (cy - r))
    sig = max(r, 6) * 1.2
    return Y0 - h * math.exp(-((x - FX) ** 2) / (2 * sig * sig))

def font(px):
    try:
        return ImageFont.load_default(size=px * SS)
    except TypeError:
        return ImageFont.load_default()

def frame(t):
    cy, r, a, ovum, stage = state(t)
    img = Image.new('RGB', (W * SS, H * SS), COL['bg'])
    d = ImageDraw.Draw(img)
    P = lambda pts: [(x * SS, y * SS) for x, y in pts]
    top = [(x, surface_y(x, cy, r)) for x in range(60, 341, 2)]
    d.polygon(P(top + [(340, YB), (60, YB)]), fill=COL['medulla'])
    d.polygon(P(top + [(340, YC), (60, YC)]), fill=COL['cortex'])
    d.line(P(top + [(340, YB), (60, YB), top[0]]), fill=COL['edge'], width=2 * SS, joint='curve')
    d.line(P([(60, YC), (340, YC)]), fill=COL['edge'], width=SS)
    if r > 0.2:
        cx, cyy, R = FX * SS, cy * SS, r * SS
        d.ellipse([cx - R, cyy - R, cx + R, cyy + R], fill=COL['gran'], outline=COL['wall'], width=SS)
        if a > 0:
            ar = (0.25 + 0.5 * a) * R
            d.ellipse([cx - ar, cyy - ar, cx + ar, cyy + ar], fill=COL['antrum'])
        oy = cy - a * 0.5 * r
        orr = max(2.0, 0.3 * r) * SS
        d.ellipse([cx - orr, oy * SS - orr, cx + orr, oy * SS + orr], fill=COL['ooc'])
    if ovum and ovum[1] > 0.2:
        oy, orr = ovum[0] * SS, ovum[1] * SS
        d.ellipse([FX * SS - orr, oy - orr, FX * SS + orr, oy + orr], fill=COL['ooc'])
    tx = font(11)
    d.text((66 * SS, 44 * SS), 'ovary surface', font=font(10), fill=COL['text'])
    d.text((66 * SS, 108 * SS), 'cortex', font=font(10), fill=COL['text'])
    d.text((66 * SS, 186 * SS), 'medulla', font=font(10), fill=COL['text'])
    d.text((8 * SS, 6 * SS), stage, font=tx, fill=COL['text'])
    return img.resize((W * OUT_SCALE, H * OUT_SCALE), Image.LANCZOS)

n = int(FPS * DUR)
frames = [frame(i / FPS).quantize(colors=128, dither=Image.Dither.NONE) for i in range(n)]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, disposal=2)
print('wrote', OUT, len(frames), 'frames', os.path.getsize(OUT) // 1024, 'KB')
