"""Offline destination photographs and bounded, interpreter-specific Tk image caches."""
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageOps, ImageTk

ASSETS = Path(__file__).parent / "assets" / "travel"
TOUR_IMAGES = {
    "HN-HTTL": "hanoi", "HN-XB2T": "hanoi",
    "PN-GT1": "cave", "PN-GT2": "cave",
    "PQ-CM": "island", "PQ-NAM": "island", "PQ-BAC": "island",
    "PQ-2DAO": "island", "PQ-3DAO": "island",
    "SG-CC": "cuchi", "SG-CG": "mangrove", "MK-CS": "mekong",
    "SG-CCMK": "mekong", "SG-HH": "river", "SG-GT": "river",
    "DN-CLC": "cham", "DN-HUE": "hue", "HL-AMB": "halong",
}
DESTINATIONS = (
    ("hà nội", "hanoi"), ("phong nha", "cave"), ("phú quốc", "island"),
    ("củ chi", "cuchi"), ("cần giờ", "mangrove"), ("cửu long", "mekong"),
    ("cù lao chàm", "cham"), ("huế", "hue"), ("hạ long", "halong"),
    ("hồ chí minh", "river"),
)


def image_key(tour_or_code):
    """Identify an actual destination. Unmapped tours receive a neutral placeholder."""
    if isinstance(tour_or_code, dict):
        code = tour_or_code.get("tour_code", tour_or_code.get("code", ""))
        destination = tour_or_code.get("destination", "").casefold()
    else:
        code, destination = str(tour_or_code), ""
    if code == "hero":
        return "halong"
    if code in TOUR_IMAGES:
        return TOUR_IMAGES[code]
    return next((key for text, key in DESTINATIONS if text in destination), "placeholder")


@lru_cache(maxsize=12)
def _source(key):
    if key == "placeholder":
        return Image.new("RGB", (800, 500), "#D9E4DB")
    with Image.open(ASSETS / (key + ".jpg")) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


def travel_photo(widget, tour_or_code, size=(320, 180), radius=0):
    """Return and retain an aspect-filled photo bound to widget's Tcl interpreter.

    Cache at most 96 render variants per Tk interpreter. A widget also retains its
    most recent photo. Passing 'hero' selects the locally bundled Ha Long photo.
    """
    width, height = (max(1, int(value)) for value in size)
    radius = max(0, min(int(radius), width // 2, height // 2))
    key = (image_key(tour_or_code), width, height, radius)
    root = widget._root()
    if not hasattr(root, "_travel_photo_cache"):
        root._travel_photo_cache = OrderedDict()
    cache = root._travel_photo_cache
    if key not in cache:
        photo = ImageOps.fit(_source(key[0]), (width, height), Image.Resampling.LANCZOS,
                             centering=(0.5, 0.45))
        if radius:
            photo = photo.convert("RGBA")
            mask = Image.new("L", (width, height), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius, fill=255)
            photo.putalpha(mask)
        cache[key] = ImageTk.PhotoImage(photo, master=widget)
        if len(cache) > 96:
            cache.popitem(last=False)
    cache.move_to_end(key)
    widget._travel_photo = cache[key]
    return cache[key]


@lru_cache(maxsize=1)
def photo_credits():
    """Return the bundled attribution records for an offline source/credits view."""
    return json.loads((ASSETS / "credits.json").read_text(encoding="utf-8"))
