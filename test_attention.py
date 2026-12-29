import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright


class Attention(unittest.TestCase):
    def test_acknowledgement(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width in (320, 390, 1280):
                with self.subTest(width=width):
                    p = browser.new_page(viewport={"width": width, "height": 844},
                                         offline=True, has_touch=width < 600)
                    p.goto(Path(__file__).with_name("playground.html").as_uri())
                    click = p.tap if width < 600 else p.click
                    def seek(n):
                        p.locator("#seek").fill(str(n))
                    click("#play")
                    click("#laundry")
                    click("#courier")
                    seek(3)
                    p.evaluate("window.oldTap = document.querySelector('#dismiss').onclick")
                    click("#courier")
                    p.evaluate("window.oldTap()")
                    self.assertEqual(p.inner_text("#now"), "Courier arriving")
                    click("#dismiss")
                    self.assertIn("Courier dismissed", p.inner_text("#why"))
                    for target in ("#bar", "#tile"):
                        self.assertIn("Laundry finished", p.get_attribute(target, "aria-label"))
                    seek(2)
                    self.assertEqual(p.inner_text("#now"), "Courier arriving")
                    seek(4)
                    self.assertEqual(p.inner_text("#now"), "Laundry finished")
                    click("#offline")
                    self.assertTrue(p.is_hidden("#dismiss"))
                    click("#timer")
                    p.locator("#dismiss").press("Enter")
                    click("#offline")
                    self.assertEqual(p.inner_text("#now"), "Laundry finished")
                    click("#dismiss")
                    self.assertEqual(p.inner_text("#now"), "Local clock")
                    click("#courier")
                    self.assertNotIn("Courier dismissed", p.inner_text("#why"))
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    p.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()
