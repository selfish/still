import json
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '.evidence'
OUT.mkdir(exist_ok=True)


class Studio(unittest.TestCase):
    def setUp(self):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        self.browser = pw.chromium.launch()
        self.addCleanup(self.browser.close)
        self.errors = []

    def page(self, width):
        p = self.browser.new_page(viewport={'width': width, 'height': 844}, offline=True,
                                  has_touch=width < 600, is_mobile=width < 600)
        p.set_default_timeout(3000)
        p.on('pageerror', lambda e: self.errors.append(str(e)))
        p.goto((ROOT/'playground.html').as_uri())
        return p

    def test_studio_link(self):
        p = self.page(390)
        p.goto((ROOT/'playground.html').as_uri() + '?studio')
        expect(p.locator('#editor')).to_be_visible()
        p.fill('#long', 'HELLO')
        p.tap('#send')
        expect(p.locator('#now')).to_have_text('HELLO')
        self.assertFalse(self.errors)

    def test_composition(self):
        for width in (320, 390, 1280):
            with self.subTest(width=width):
                p = self.page(width)
                click = p.tap if width < 600 else lambda sel: p.locator(sel).press('Enter')
                click('#play'); click('#laundry'); click('#studio')
                p.fill('#long', 'rain in'); p.fill('#short', 'rain')
                p.select_option('#rank', '4'); p.select_option('#life', '25')
                click('[title=Leaf]'); click('[title=Sky]')
                def snap():
                    return p.evaluate('[bar,tile].map(c=>c.toDataURL())')
                before = snap()
                click('#sketch summary'); click('#pixels button:first-child')
                self.assertTrue(all(a != b for a, b in zip(before, snap())))
                click('#sketch summary')
                for id_, msg in [('bar','RAIN IN'), ('tile','RAIN')]:
                    self.assertTrue(p.get_attribute('#'+id_, 'aria-label').endswith(msg))
                p.screenshot(path=OUT/f'studio-{width}.png', full_page=True)
                self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                click('#save'); preview = snap(); click('#send')
                self.assertEqual(snap(), preview)
                click('#timer'); p.locator('#seek').fill('12')
                self.assertEqual(p.inner_text('#now'), 'RAIN IN')
                p.screenshot(path=OUT/f'signal-{width}.png', full_page=True)
                self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                click('#studio'); p.fill('#long','SUN'); click('#send')
                self.assertEqual(p.inner_text('#now'), 'SUN')
                p.locator('#seek').fill('11'); click('#dismiss')
                self.assertEqual(p.inner_text('#now'), 'RAIN IN')
                p.locator('#seek').fill('25')
                self.assertEqual(p.inner_text('#now'), 'Laundry finished')
                p.reload(); click('#play'); click('#custom')
                self.assertEqual(snap(), preview)
                click('#quiet'); self.assertIn('muted', p.inner_text('#why'))
                click('#offline'); click('#quiet')
                self.assertEqual(p.inner_text('#now'), 'RAIN IN')
                p.close()
        self.assertFalse(self.errors)

    def test_withdraw_waiting_update(self):
        p = self.page(390)
        p.click('#play'); p.click('#studio'); p.click('#send'); p.click('#timer')
        p.evaluate('() => { window.oldClear = document.querySelector("#clear").onclick }')
        p.locator('#seek').fill('2'); p.click('#custom')
        p.evaluate('oldClear()')
        self.assertIn('TEA UP waits', p.inner_text('#why'))
        p.locator('#seek').fill('4'); p.click('#clear')
        self.assertIn('cleared by Studio', p.inner_text('#why'))
        p.locator('#seek').fill('12')
        self.assertEqual(p.inner_text('#now'), 'Local clock')
        p.locator('#seek').fill('3'); p.click('#dismiss')
        self.assertEqual(p.inner_text('#now'), 'TEA UP')
        p.locator('#seek').fill('31')
        self.assertEqual(p.inner_text('#now'), 'TEA UP')
        p.locator('#seek').fill('32')
        self.assertEqual(p.inner_text('#now'), 'Local clock')
        self.assertFalse(self.errors)

    def test_files(self):
        p = self.page(320)
        p.click('#studio'); p.click('#transfer summary')
        with p.expect_download() as event:
            p.click('#export')
        raw = event.value.path().read_bytes()
        design = json.loads(raw)
        p.fill('#long', 'BAD!'); self.assertTrue(p.is_disabled('#send'))
        def upload(buf):
            p.set_input_files('#import', dict(name='test.json', mimeType='application/json', buffer=buf))
        upload(raw)
        expect(p.locator('#feedback')).to_contain_text('Imported')
        self.assertEqual(p.evaluate('draft()'), design)
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        cases = [b'null', b'{', b' '*2049, b'{"ttl":1,' + raw[1:]]
        for k,v in [('version',2), ('priority',True), ('ttl',1.5), ('ttl',121), ('tile','ABCDE'),
                    ('bar','<img>'), ('icon','0'*49), ('color','constructor'), ('__proto__',{}), ('bar',['A'])]:
            cases.append(json.dumps({**design,k:v}).encode())
        for buf in cases:
            p.fill('#long','SAFE'); upload(buf)
            expect(p.locator('#feedback')).to_have_class('error')
            self.assertEqual(p.input_value('#long'),'SAFE')
        p.evaluate('() => { Storage.prototype.setItem=()=>{throw Error()} }')
        p.click('#save'); self.assertIn('unavailable',p.inner_text('#feedback'))
        self.assertFalse(self.errors)


if __name__ == '__main__':
    unittest.main()
