#!/usr/bin/env python3
"""
Generate crisp, self-contained UI sprites & official Palestine AR Go app icon:
  - UnityProject/Assets/Resources/AppIcon.png (512x512 Dome of the Rock + Olive Branch + AR Compass)
  - UnityProject/Assets/Resources/UI/RoundedPanel.png (64x64 9-slice ready)
  - UnityProject/Assets/Resources/UI/Circle.png (128x128 smooth antialiased)
  - UnityProject/Assets/Resources/UI/Ring.png (128x128 hollow radar ring)
"""

import math
import os
from PIL import Image, ImageDraw

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RES_DIR = os.path.join(REPO_ROOT, "UnityProject", "Assets", "Resources")
UI_DIR = os.path.join(RES_DIR, "UI")
os.makedirs(UI_DIR, exist_ok=True)


def make_app_icon():
    size = 1024  # draw at 2x and downsample to 512 for razor-sharp antialiasing
    img = Image.new("RGBA", (size, size), (14, 34, 24, 255))
    draw = ImageDraw.Draw(img)

    # Rich vertical emerald-olive gradient background
    for y in range(size):
        t = y / (size - 1)
        r = int(12 + 20 * t)
        g = int(28 + 38 * t)
        b = int(22 + 18 * t)
        draw.line([(0, y), (size, y)], fill=(r, g, b, 255))

    cx, cy = size // 2, size // 2
    gold = (242, 192, 52, 255)
    gold_hi = (255, 226, 120, 255)
    gold_dk = (182, 134, 28, 255)
    turq = (24, 144, 148, 255)
    cobalt = (22, 64, 124, 255)
    ivory = (238, 228, 204, 255)
    olive = (94, 158, 76, 255)
    crimson = (196, 38, 46, 255)

    # AR Compass outer reticle rings + cardinal ticks
    draw.ellipse([cx - 430, cy - 430, cx + 430, cy + 430], outline=gold, width=22)
    draw.ellipse([cx - 372, cy - 372, cx + 372, cy + 372], outline=(242, 192, 52, 120), width=8)
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        inner_r = 398 if ang_deg == 270 else 355
        x1, y1 = cx + math.cos(rad) * inner_r, cy + math.sin(rad) * inner_r
        x2, y2 = cx + math.cos(rad) * 452, cy + math.sin(rad) * 452
        draw.line([(x1, y1), (x2, y2)], fill=crimson if ang_deg == 270 else gold_hi, width=18)

    # Stepped Jerusalem stone base plinth
    draw.rectangle([cx - 255, cy + 168, cx + 255, cy + 218], fill=ivory)
    draw.rectangle([cx - 230, cy + 132, cx + 230, cy + 170], fill=(224, 212, 184, 255))

    # Octagonal facade with cobalt & turquoise bands
    draw.rectangle([cx - 205, cy - 12, cx + 205, cy + 136], fill=cobalt)
    draw.rectangle([cx - 205, cy - 12, cx + 205, cy + 44], fill=turq)
    # 5 decorative blind arches
    for ax in (-145, -72, 0, 72, 145):
        draw.rounded_rectangle([cx + ax - 20, cy + 54, cx + ax + 20, cy + 132], radius=16, fill=(14, 34, 58, 255))

    # Sloped lead roof & gold cornice
    draw.polygon([(cx - 220, cy - 12), (cx + 220, cy - 12), (cx + 128, cy - 58), (cx - 128, cy - 58)], fill=(156, 162, 168, 255))
    draw.rectangle([cx - 222, cy - 18, cx + 222, cy - 2], fill=gold)

    # Cylindrical drum
    draw.rectangle([cx - 126, cy - 134, cx + 126, cy - 54], fill=cobalt)
    draw.rectangle([cx - 126, cy - 134, cx + 126, cy - 110], fill=gold)
    for wx in (-86, -43, 0, 43, 86):
        draw.rounded_rectangle([cx + wx - 11, cy - 100, cx + wx + 11, cy - 64], radius=8, fill=turq)

    # Gleaming Golden Dome (seated flush onto drum cornice)
    draw.pieslice([cx - 132, cy - 266, cx + 132, cy - 2], 180, 360, fill=gold)
    draw.pieslice([cx - 110, cy - 254, cx + 65, cy - 18], 185, 290, fill=gold_hi)
    draw.arc([cx - 132, cy - 266, cx + 132, cy - 2], 180, 360, fill=gold_dk, width=8)
    # Finial & upward crescent
    draw.rectangle([cx - 8, cy - 324, cx + 8, cy - 262], fill=gold)
    draw.ellipse([cx - 18, cy - 298, cx + 18, cy - 264], fill=gold_hi)
    draw.arc([cx - 26, cy - 366, cx + 26, cy - 314], 315, 225, fill=gold_hi, width=10)

    # Symmetrical golden-olive wreath arcs hugging lower rim with connected stems
    for side in (-1, 1):
        stem_pts = []
        for i in range(6):
            t = i / 5.0
            ang = math.radians(22 + t * 52)
            px = cx + side * math.sin(ang) * 305
            py = cy + 68 + math.cos(ang) * 208
            stem_pts.append((px, py))
        draw.line(stem_pts, fill=gold_dk, width=8)
        for px, py in stem_pts:
            draw.ellipse([px - 28, py - 14, px + 28, py + 14], fill=olive, outline=gold_hi, width=3)

    out = img.resize((512, 512), Image.Resampling.LANCZOS)
    path = os.path.join(RES_DIR, "AppIcon.png")
    out.save(path)
    print(f"[OK] Saved {path} ({os.path.getsize(path)/1024:.1f} KB)")


def make_ui_sprites():
    # RoundedPanel (9-slice ready 128x128 white sprite tinted at runtime)
    s = 128
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([2, 2, s - 3, s - 3], radius=24, fill=(255, 255, 255, 255))
    img.save(os.path.join(UI_DIR, "RoundedPanel.png"))

    # Circle (128x128)
    s2 = 256
    img_c = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
    dc = ImageDraw.Draw(img_c)
    dc.ellipse([8, 8, s2 - 8, s2 - 8], fill=(255, 255, 255, 255))
    img_c.resize((128, 128), Image.Resampling.LANCZOS).save(os.path.join(UI_DIR, "Circle.png"))

    # Ring (128x128 hollow)
    img_r = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img_r)
    dr.ellipse([12, 12, s2 - 12, s2 - 12], outline=(255, 255, 255, 255), width=22)
    img_r.resize((128, 128), Image.Resampling.LANCZOS).save(os.path.join(UI_DIR, "Ring.png"))
    print(f"[OK] Saved UI sprites to {UI_DIR}")


if __name__ == "__main__":
    make_app_icon()
    make_ui_sprites()
