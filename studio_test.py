from playwright.sync_api import sync_playwright,expect
from pathlib import Path
from PIL import Image
before=set(Path('data').glob('*.png'))
with sync_playwright() as p:
 b=p.chromium.launch()
 t=b.new_page(viewport={'width':1440,'height':1000})
 t.set_default_timeout(16000)
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.on('console',lambda m:print(m.text[:300]) if m.type=='error' else None)
 t.goto('http://127.0.0.1:3000')
 t.locator('.roi').first.wait_for()
 t.wait_for_timeout(500)
 for w,h in [(1440,1000),(390,844),(1024,768)]:
    t.set_viewport_size({'width':w,'height':h})
    t.wait_for_timeout(300)
    t.screenshot(path=f'screens/studio{w}.png',full_page=True)
    print(w,t.evaluate('document.documentElement.scrollWidth'))
    assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
 t.locator('.finding').first.click()
 expect(t.locator('.chosen')).to_have_count(1)
 t.get_by_text('Tooth mask',exact=True).click()
 t.locator('.mask').wait_for()
 t.locator('input[type=file]').set_input_files('models/panorama.png')
 t.get_by_text('Your panorama',exact=True).wait_for()
 t.locator('.plate img').first.wait_for()
 t.get_by_text('Clear & return to sample').click()
 t.locator('.roi').first.wait_for()
 t.locator('input[type=file]').set_input_files({'name':'fake.png','mimeType':'image/png','buffer':b'bad'})
 t.locator('[role=alert]').wait_for()
 assert not errors,errors
 assert set(Path('data').glob('*.png'))==before
 b.close()
print('PASS')
