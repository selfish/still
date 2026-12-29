from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
out = root / '.evidence'
out.mkdir(mode=0o700, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for label, width, height in [('desk',1280,900), ('phone',390,844), ('mini',320,690)]:
        page = browser.new_page(viewport=dict(width=width,height=height),has_touch=width<600,is_mobile=width<600,offline=True)
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto((root/'playground.html').as_uri())
        click=page.tap if width<600 else page.click
        click('#play')
        page.screenshot(path=out/f'{label}.png',full_page=True)
        def seek(s):
            page.locator('#seek').fill(str(s))
        def expect(title,reason=''):
            assert page.inner_text('#now')==title, page.inner_text('#now')
            assert reason in page.inner_text('#why'),page.inner_text('#why')
            for target in ['#bar','#tile']:
                assert (title if title!='Local clock' else ': ') in page.get_attribute(target,'aria-label')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        expect('Local clock')
        seek(1)
        click('#laundry');click('#courier');click('#deploy')
        expect('Courier arriving','Laundry waits')
        page.screenshot(path=out/f'{label}-collision.png',full_page=True)
        click('#quiet');expect('Local clock','muted')
        click('#timer');expect('Kitchen timer finished')
        click('#offline');expect('Kitchen timer finished')
        click('#meeting');expect('Kitchen timer finished','Meeting dropped')
        seek(13);expect('Local clock','Expired: Kitchen timer')
        click('#quiet');expect('Local clock','hidden')
        seek(21);click('#offline');expect('Laundry finished','Expired: Courier')
        seek(56);expect('Local clock','Expired')
        seek(1);expect('Kitchen timer finished')
        seek(0);click('#meeting');seek(22);expect('Meeting starting')
        click('#reset');expect('Local clock')
        page.locator('#play').press('Space');assert 'Play' in page.inner_text('#play')
        click('#deploy'); expect('Deployment complete')
        seek(39);click('#deploy');seek(40);expect('Deployment complete')
        seek(120); assert page.is_disabled('#deploy')
        click('#play');expect('Deployment complete')
        from playwright.sync_api import expect as browser_expect
        browser_expect(page.locator('#seek')).to_have_value('1', timeout=3000)
        assert page.evaluate('''() => {
          const a={kind:'laundry',seq:0,at:0,priority:2,ttl:10};
          const b={...a,kind:'deploy',seq:1};
          return decide([a,b],0).winner===b && !decide([a,b],10).winner
        }''')
        assert not errors,errors
        print(label,'passed offline replay, collision, quiet, outage, exact TTL, fallback, branching, reset and keyboard')
        page.close()
    browser.close()
