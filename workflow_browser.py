from playwright.sync_api import sync_playwright,expect
from test_flow import app,TestClient,tmp
import os
from pathlib import Path
os.environ.pop('DG_PASSWORD')
import threading,uvicorn,time
server=uvicorn.Server(uvicorn.Config(app,port=8766,log_level="error"))
threading.Thread(target=server.run,daemon=True).start()
while not server.started:time.sleep(.05)
def route(r):
    r.continue_(url=r.request.url.replace(':3000/',':8766/'))
with sync_playwright() as p:
    b=p.chromium.launch()
    t=b.new_page()
    t.set_default_timeout(8000)
    t.route('**/api/v1/**',route)
    t.goto('http://127.0.0.1:3000/workspace')
    def click(s):t.get_by_role('button',name=s,exact=True).first.click()
    click('New case')
    t.on('dialog',lambda d:d.accept('Synthetic Tester'))
    click('+ Create patient')
    t.get_by_text('Synthetic Tester',exact=True).wait_for(state='attached')
    t.locator('input[type=file]').set_input_files(Path(tmp.name,'demo.png'))
    t.get_by_text('Mean gray',exact=False).wait_for()
    for label,value in [('Image tooth','14'),('Clinical notes','Restoration #14'),('Treatment plan','Restoration'),('Claim tooth','16'),('Procedure','Restoration')]:
        t.get_by_label(label).fill(value)
    click('Save & run verification')
    t.get_by_text('Tooth number mismatch',exact=True).wait_for()
    t.get_by_label('Claim tooth').fill('14')
    click('Save & run verification')
    expect(t.get_by_text('Tooth number mismatch',exact=True)).to_have_count(0)
    click('Mark reviewed')
    t.get_by_text('Reviewed',exact=False).last.wait_for()
    click('Report')
    with t.expect_download() as dl:t.get_by_text('Download PDF').click()
    assert dl.value.path().read_bytes().startswith(b'%PDF')
    print('PASS browser correction, review and PDF')
    b.close()


