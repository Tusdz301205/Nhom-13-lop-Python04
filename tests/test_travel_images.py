"""Verify offline photo provenance and prevent cross-interpreter Tk images."""
import hashlib
import tkinter as tk
import unittest

from PIL import Image

from gui.travel_images import ASSETS, image_key, photo_credits, travel_photo
from tests.tk_workspace import create_window


class TravelImageTests(unittest.TestCase):
    def test_bundled_photo_provenance_and_mapping(self):
        credits = photo_credits()
        self.assertEqual(len(credits), 10)
        for credit in credits:
            path = ASSETS / credit["file"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), credit["sha256"])
            self.assertTrue(credit["source"].startswith("https://commons.wikimedia.org/wiki/File:"))
            self.assertTrue(credit["license"])
            self.assertTrue(credit["author"])
            with Image.open(path) as photo:
                self.assertGreater(photo.width, 500)
                self.assertLessEqual(photo.width, 1400)
        self.assertEqual(image_key("PN-GT2"), "cave")
        self.assertEqual(image_key({"code": "NEW", "destination": "Huế"}), "hue")
        self.assertEqual(image_key("PN-TL1"), "placeholder")

    def test_photo_cache_is_bounded_and_matches_tk_interpreter(self):
        window = create_window()
        other = tk.Tk()
        other.withdraw()
        try:
            first = travel_photo(window, "hero", (120, 80), 12)
            self.assertIs(first, travel_photo(window, "hero", (120, 80), 12))
            self.assertEqual((first.width(), first.height()), (120, 80))
            second = travel_photo(other, "hero", (120, 80), 12)
            self.assertIsNot(first, second)
            self.assertIs(first.tk, window.tk)
            self.assertIs(second.tk, other.tk)
            for width in range(40, 145):
                travel_photo(window, "HN-XB2T", (width, 30), 5)
            self.assertLessEqual(len(window._root()._travel_photo_cache), 96)
            self.assertIs(window._travel_photo.tk, window.tk)
        finally:
            window.destroy()
            other.destroy()
