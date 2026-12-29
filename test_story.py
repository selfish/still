import json
import os
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from test_rehearsal import ROOT, Static, OUT


class Story(unittest.TestCase):
    def setUp(self):
        OUT.mkdir(exist_ok=True)
        self.url = 'https://still.nit.ai/'
        if os.environ.get('STILL_TEST_LIVE') != '1':
            server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Static, directory=str(ROOT)))
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.url = f'http://127.0.0.1:{server.server_port}/'
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        self.browser = pw.chromium.launch()
        self.addCleanup(self.browser.close)

    def test_story(self):
        for width in (1280,390,320,768):
            errors, urls = [], []
            p = self.browser.new_page(viewport={'width': width,'height':850},
                                      has_touch=width<600, is_mobile=width<600)
            p.on('pageerror',lambda error: errors.append(str(error)))
            p.on('request',lambda r: urls.append(r.url))
            p.goto(self.url)
            click = p.tap if width<600 else p.click
            expect(p.locator('#samples canvas')).to_have_count(5)
            expect(p.get_by_role('link', name='Compare six alternatives', exact=False)).to_have_attribute(
                'href', 'https://github.com/selfish/still/blob/main/CHALLENGE.md')
            p.evaluate('document.fonts.ready')
            p.screenshot(path=OUT/f'story-{width}.png',full_page=True)
            self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            for i,label in [(0,'WASHED'),(1,'RAIN'),(2,'DOOR')]:
                click(f'[data-mode="{i}"]')
                expect(p.locator('#matrix')).to_have_attribute('aria-label',label)
            click('#answer')
            self.assertIn('16 seconds',p.inner_text('#reason'))
            expect(p.locator('#matrix')).to_have_attribute('aria-label','WASHED')
            click('#reset'); click('#answer'); click('#edit')
            expect(p.locator('.display').last).to_have_attribute('aria-label','Still: WASHED')
            self.assertEqual(p.input_value('#seek'),'10')
            self.assertIn('DOOR · cleared at 10s',p.inner_text('#outcomes'))
            self.assertFalse(errors,errors)
            self.assertTrue(all(urlsplit(url).netloc==urlsplit(self.url).netloc for url in urls),urls)
            p.close()
        print('Comparison, acknowledgement and custom scene passed at',self.url)

    def test_stamp_round_trip(self):
        for width in (320, 1280):
            mobile = width < 600
            p = self.browser.new_page(viewport={'width': width, 'height': 800},
                                      has_touch=mobile, is_mobile=mobile)
            click = p.tap if mobile else lambda selector: p.locator(selector).press('Enter')
            p.set_default_timeout(8000)
            p.goto(self.url, timeout=25000)
            click('#design')
            p.fill('#long', 'TOOLONG'); click('#race')
            expect(p.locator('#feedback')).to_contain_text('6 Bar')
            p.fill('#long', 'TEA UP'); click('[title=Sky]')
            click('#sketch summary'); click('#pixels button:first-child'); click('#sketch summary')
            bits = p.evaluate('draft().icon')
            self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            click('#race')
            expect(p.locator('#reason')).to_contain_text('DOOR wins')
            click('#next')
            expect(p.locator('#reason')).to_contain_text('TEA UP returns')
            p.evaluate('scrollTo(0,0)')
            p.screenshot(path=OUT/f'stamp-{width}.png')
            click('#share'); self.assertIn('#v2=', p.url)
            p.reload(timeout=25000)
            expect(p.locator('.display').last).to_have_attribute('aria-label','Still: TEA UP')
            click('#bench summary')
            with p.expect_download() as d:
                click('#exportClock')
            frames = json.loads(d.value.path().read_text())['frames']
            self.assertEqual([f['start'] for f in frames], [0,5,10])
            for f in frames[::2]:
                self.assertEqual([f['rgb'][i//7*32+i%7] for i in range(49)],
                                 [int(b)*0x68d8fa for b in bits])
            p.goto(p.url.replace(bits, '0'*49))
            expect(p.locator('#notice')).to_contain_text('Invalid link')
            click('#reset'); expect(p.locator('#notice')).to_be_empty()
            p.close()

    def test_old_link(self):
        p = self.browser.new_page()
        p.goto(self.url+'?studio',wait_until='commit')
        expect(p.locator('#editor')).to_be_visible()

    def test_evidence(self):
        p = self.browser.new_page()
        p.goto(self.url+'rehearsal/#desk')
        p.click('#bench summary')
        with p.expect_download() as d:
            p.click('#exportClock')
        frames = json.loads(d.value.path().read_text())['frames']
        actual = p.request.get(self.url+'story/desk.json').json()
        self.assertEqual([f['rgb'] for f in frames],actual)
        self.assertEqual([f['start'] for f in frames],[0,8,14,15,23])
        print('Five readbacks match exported Quiet desk pixels')
