import http.client
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from companion import Companion, HOST

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '.evidence'
OUT.mkdir(exist_ok=True)


class Input(unittest.TestCase):
    def setUp(self):
        server = Companion(0)
        self.port = server.server_port
        self.assertEqual(server.server_address, (HOST, self.port))
        thread = threading.Thread(target=server.serve_forever, args=(0.05,))
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

    def test_boundary(self):
        def request(path='/send', body=b'{}', method='POST', **headers):
            c = http.client.HTTPConnection(HOST, self.port, timeout=3)
            try:
                c.request(method, path, body, {'X-Still':'1', 'Content-Type':'application/json', **headers})
                r = c.getresponse()
                self.assertIsNone(r.getheader('Access-Control-Allow-Origin'))
                return r.status, r.read()
            finally:
                c.close()
        good = (ROOT/'README.md').read_bytes().split(b'```json\n')[1].split(b'```')[0]
        self.assertEqual(request(body=good)[0], 204)
        snapshot = lambda: request('/signal', method='GET')
        before = snapshot()
        for headers in [{'Host':'other.invalid'}, {'Origin':'null'}, {'Origin':'https://other.invalid'},
                        {'Sec-Fetch-Site':'cross-site'}, {'X-Still':'0'}]:
            self.assertEqual(request('/clear', **headers)[0], 403)
            self.assertNotEqual(request('/signal', method='GET', **headers)[0], 200)
        self.assertEqual(request('/../README.md', method='GET')[0], 404)
        self.assertEqual(request('/clear', **{'Content-Type':'text/plain'})[0], 415)
        self.assertEqual(request(body=b'a'*2049)[0], 413)
        for bad in [b'\xff', b'[]', b'{"ttl":1,'+good[1:], b'['*1000+b']'*1000] + [
                json.dumps({**json.loads(good), k:v}).encode() for k,v in
                [('version',True), ('ttl',121), ('priority',0), ('icon','0'*49), ('tile','A\n'),
                 ('bar','<svg>'), ('url','data:'), ('color',{})]]:
            self.assertEqual(request(body=bad)[0], 400)
        self.assertEqual(snapshot(), before)

    def test_export_to_displays(self):
        url = f'http://{HOST}:{self.port}/'
        with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
            path = Path(folder)/'still.json'
            def cli(*args):
                subprocess.run([sys.executable, '-B', ROOT/'companion.py', '--port', str(self.port), *args], check=True)
            browser = pw.chromium.launch()
            p = browser.new_page(viewport={'width':390,'height':844})
            errors = []
            p.on('pageerror', lambda e: errors.append(str(e)))
            p.on('request', lambda r: errors.append(r.url) if not r.url.startswith(url) else None)
            p.goto(url+'studio'); p.click('#studio'); p.fill('#long','TEA HOT'); p.fill('#short','CUP')
            p.click('[title=Apricot]'); p.click('#transfer summary')
            with p.expect_download() as result:
                p.click('#export')
            result.value.save_as(path)
            def pixels():
                # Exclude the elapsed lifetime rail: CLI time starts before the first poll.
                return p.evaluate('''[bar,tile].map(c=>{
                    const cut=document.createElement('canvas');
                    cut.width=c.width; cut.height=c.height-16;
                    cut.getContext('2d').drawImage(c,0,0);
                    return cut.toDataURL();
                })''')
            preview = pixels()
            p.goto(url); p.click('#laundry'); cli('send',path)
            now = p.locator('#now')
            expect(now).to_have_text('TEA HOT')
            self.assertEqual(pixels(), preview)
            self.assertTrue(p.get_attribute('#tile','aria-label').endswith('CUP'))
            p.screenshot(path=OUT/'local.png',full_page=True)
            p.click('#quiet'); expect(now).to_have_text('Local clock'); p.click('#quiet')
            p.click('#timer'); cli('clear'); expect(p.locator('#why')).to_contain_text('cleared by local input')
            p.click('#dismiss'); expect(now).to_have_text('Laundry finished')
            cli('send',path); expect(now).to_have_text('TEA HOT'); p.click('#dismiss')
            p.wait_for_timeout(1100); expect(now).to_have_text('Laundry finished')
            cli('send',path); expect(now).to_have_text('TEA HOT')
            path.write_text(json.dumps({**json.loads(path.read_text()), 'bar':'COLD','ttl':2}))
            cli('send',path); expect(now).to_have_text('COLD'); expect(now).to_have_text('Laundry finished')
            p.reload(); expect(p.locator('#connection')).to_contain_text('listening'); expect(now).to_have_text('Local clock')
            p.evaluate('base-=121000'); p.click('#timer'); expect(now).to_have_text('Kitchen timer finished')
            self.assertFalse(errors, errors)
            browser.close()


if __name__ == '__main__':
    unittest.main()
