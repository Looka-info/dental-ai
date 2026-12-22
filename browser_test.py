from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image
Path('screens').mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch()
 t=b.new_page(viewport={'width':1440,'height':1000})
 t.on('pageerror',lambda e:print('ERROR',e))
 t.on('console',lambda m:print(m.text[:300]) if m.type=='error' else None)
 t.goto('http://127.0.0.1:3000/workspace')
 t.wait_for_selector('aside',timeout=60000)
 for i in range(12):
    t.locator('aside button').nth(i).click()
    if i==2:
        t.locator('input[type=file]').set_input_files('models/region_example.png')
        t.get_by_text('Mean gray',exact=False).wait_for()
        t.get_by_text('Locate findings',exact=True).click()
        t.locator('.det-region').first.wait_for()
        assert t.locator('.det-region').count()==t.locator('.regions button').count()
        t.locator('.regions button').first.click()
        assert t.locator('.regions button.active').count()==1
        t.locator('.regions button').first.click()
        t.evaluate('window.scrollTo(0,0)')
        t.screenshot(path='screens/region_example.png')
        t.get_by_text('Hide regions',exact=True).click()
    if i==3:
        t.get_by_text('Locate findings',exact=True).click()
        t.locator('.regions').wait_for()
        assert t.locator('.det-region').count()==t.locator('.regions button').count()
        print('Predicted regions',t.locator('.det-region').count())
        if t.locator('.det-region').count():
            t.locator('.regions button').first.click()
            assert t.locator('.regions button.active').count()==1
            t.locator('.regions button').first.click()
        t.evaluate('window.scrollTo(0,0)')
        t.screenshot(path='screens/detector.png')
        t.get_by_text('Segment teeth',exact=True).click()
        assert t.locator('.det-region').count()==0
        t.wait_for_function("document.querySelector('img[alt]')?.naturalWidth===640")
        t.get_by_role('button',name='Check conditions').click()
        t.locator('.conditions [aria-live]').wait_for()
        t.locator('.conditions').first.screenshot(path='screens/conditions.png')
    if i==8:
        t.get_by_role('button',name='External centers').click()
        assert t.locator('.conditions tbody tr').count()==12
        t.locator('.conditions').first.screenshot(path='screens/external.png')
        t.get_by_role('button',name='Internal test').click()
    t.wait_for_timeout(300)
    print(t.locator('h1').first.inner_text(),flush=True)
    assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
    t.screenshot(path=f'screens/{i}.png')
    im=Image.open(f'screens/{i}.png')
    im.thumbnail((360,250))
    if i==0:sheet=Image.new('RGB',(1080,1000))
    sheet.paste(im,(360*(i%3),250*(i//3)))
 sheet.save('screens/contact.png')
 b.close()





