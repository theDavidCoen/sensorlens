#!/usr/bin/env python3
"""Build the launcher icons from site/icon-maskable-512.png. Outputs are committed."""
import pathlib
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "site" / "icon-maskable-512.png"
RES = ROOT / "android" / "app" / "src" / "main" / "res"
LEGACY = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}
FOREGROUND = {
    "mipmap-mdpi": 108,
    "mipmap-hdpi": 162,
    "mipmap-xhdpi": 216,
    "mipmap-xxhdpi": 324,
    "mipmap-xxxhdpi": 432,
}


def save(image, folder, name, size):
    dest = RES / folder
    dest.mkdir(parents=True, exist_ok=True)
    image.resize((size, size), Image.Resampling.LANCZOS).save(dest / name, "PNG")


def main():
    image = Image.open(SRC).convert("RGBA")
    for folder, size in LEGACY.items():
        save(image, folder, "ic_launcher.png", size)
        save(image, folder, "ic_launcher_round.png", size)
    for folder, size in FOREGROUND.items():
        save(image, folder, "ic_launcher_foreground.png", size)
    xml = RES / "mipmap-anydpi-v26"
    xml.mkdir(parents=True, exist_ok=True)
    body = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/icon_background" />
    <foreground android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
"""
    (xml / "ic_launcher.xml").write_text(body, encoding="utf-8")
    (xml / "ic_launcher_round.xml").write_text(body, encoding="utf-8")
    print("wrote launcher icons from", SRC)


if __name__ == "__main__":
    main()
