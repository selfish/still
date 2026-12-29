"""Exercise the shipped browser app locally, or the same cases on Pages."""
import json
import os
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / '.evidence'


class Static(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Rehearsal(unittest.TestCase):
    def setUp(self):
        OUT.mkdir(exist_ok=True)
        if os.environ.get('STILL_TEST_LIVE') == '1':
            self.url = 'https://still.nit.ai/rehearsal/'
        else:
            server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Static, directory=str(ROOT / 'rehearsal')))
            self.addCleanup(server.server_close)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.shutdown)
            self.url = f'http://127.0.0.1:{server.server_port}/'
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        self.browser = pw.chromium.launch()
        self.addCleanup(self.browser.close)

    def page(self, width):
        page = self.browser.new_page(viewport={'width': width, 'height': 850},
                                     is_mobile=width<600, has_touch=width<600)
        page.set_default_timeout(5000)
        page.goto(self.url, timeout=20000)
        return page

    def test_policy(self):
        for width in (390, 1280, 320):
            with self.subTest(width=width):
                p = self.page(width)
                click = p.tap if width<600 else p.click
                def labels():
                    return p.locator('.display').evaluate_all('els=>els.map(e=>e.getAttribute("aria-label"))')
                self.assertEqual(labels(), ['Queue: WASHED','Replace: RAIN','Still: DOOR'])
                self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                p.screenshot(path=OUT/f'rehearsal-{width}.png', full_page=True)
                p.fill('#seek','15')
                self.assertEqual(labels()[2], 'Still: WASHED')
                p.fill('#seek','26')
                self.assertEqual(labels(), ['Queue: DOOR','Replace: CLOCK','Still: CLOCK'])
                self.assertIn('deadline',p.inner_text('#reason'))
                click('#next'); self.assertEqual(labels()[0], 'Queue: RAIN')
                click('#reset'); p.locator('#rows select').nth(2).select_option('5')
                self.assertEqual(labels()[2], 'Still: RAIN')
                click('#add'); p.locator('#rows input[type=text]').last.fill('TEST')
                click('#share'); self.assertIn('#v1=',p.url)
                p.reload(); self.assertEqual(p.locator('#rows input[type=text]').last.input_value(),'TEST')
                click('#rows .line:last-child button');self.assertEqual(p.locator('.line').count(),3)
                p.close()

    def test_desk(self):
        for width in (320,390,1280):
            p=self.page(width)
            click=p.tap if width<600 else p.click
            p.goto(self.url+'#desk')
            expect(p.locator('.display').last).to_have_attribute('aria-label','Still: CALL')
            self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            p.screenshot(path=OUT/f'desk-{width}.png',full_page=True)
            for sec, text in [(10,'CALL · cleared at 10s'),(12,'MEET · expired at 12s unseen'),(14,'BUILD · showing · waited 11s')]:
                click('#next')
                self.assertEqual(p.input_value('#seek'),str(sec))
                self.assertIn(text,p.inner_text('#outcomes'))
                self.assertEqual(p.locator('.display').last.get_attribute('aria-label'),'Still: '+('BUILD' if sec==14 else 'CLOCK'))
            p.fill('#to','2'); self.assertTrue(p.is_disabled('#flow'))
            p.fill('#to','18'); p.get_by_label('Clear (s)').first.fill('13')
            click('#share');p.reload()
            self.assertIn('BUILD · cleared at 13s',p.inner_text('#outcomes'))
            self.assertIn('Quiet until 18s',p.inner_text('#reason'))
            p.get_by_label('Clear (s)').first.fill('24');self.assertTrue(p.is_disabled('#share'))
            p.close()

    def test_clock(self):
        from rehearsal.clock import read_plan
        for width in (320, 1280):
            p = self.page(width)
            p.goto(self.url+'#desk')
            p.click('#bench summary')
            self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            with p.expect_download() as dl:
                p.click('#exportClock')
            output = OUT/'still-clock.json'
            dl.value.save_as(output)
            plan = read_plan(output)
            self.assertEqual([(f['start'],f['end'],f['text']) for f in plan],
                             [(0,3,'BUILD'),(8,10,'CALL'),(14,15,'BUILD'),
                              (15,23,'TESTS'),(23,24,'BUILD')])
            for frame in plan:
                p.fill('#seek',str(frame['start']))
                seen = p.locator('.display').last.evaluate("""canvas => Array.from({length:256},(_,i)=>{
                    const [r,g,b] = canvas.getContext('2d').getImageData((i%32)*8,Math.floor(i/32)*8,1,1).data;
                    const c=(r<<16)+(g<<8)+b; return c===0x22251f ? 0 : c;})""")
                self.assertEqual(frame['rgb'],seen)
            p.fill('#to','2'); self.assertTrue(p.is_disabled('#exportClock'))
            p.close()
        print('Validated clock replay and canvas pixels from', self.url)

    def test_output(self):
        p=self.page(1280)
        p.locator('.line input[type=number]').nth(1).fill('4')
        p.locator('.line:nth-child(2) input[type=number]').nth(1).fill('1')
        p.click('#bridge summary'); p.fill('#prefix','demo')
        with p.expect_download() as download:
            p.click('#flow')
        path=OUT/'rehearsal-flow.json'
        download.value.save_as(path)
        flow=json.loads(path.read_text())
        self.assertEqual([n['type'] for n in flow],['tab']+['inject']*8+['function','debug'])
        self.assertIn('demo',flow[-2]['func'])
        self.assertTrue(all(not n.get('once') for n in flow))
        print('Exported debug flow from',self.url)

    def test_rejections(self):
        p=self.page(390)
        p.goto(self.url+'#v1=%5B%5B%5D%2C0%5D')
        self.assertIn('Invalid link',p.inner_text('#notice'))
        p.locator('input[type=text]').first.fill('<bad>')
        self.assertTrue(p.is_disabled('#share') and p.is_disabled('#flow'))
        p.click('#reset');p.click('#bridge summary');p.fill('#prefix','home/#');p.click('#flow')
        self.assertIn('prefix',p.inner_text('#bridgeNote'))
        p.click('#play')
        expect(p.locator('#seek')).not_to_have_value('9')
        p.click('#play'); self.assertEqual(p.inner_text('#play'),'Play')