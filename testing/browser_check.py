"""Optional regression check. Requires Playwright and Chromium. Uses a temporary database."""
import sys
import threading
import tempfile
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app

def exercise(url):
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'))
        t=browser.new_page(viewport={'width':1360,'height':860})
        t.set_default_timeout(5000)
        errors=[]
        t.on('pageerror',lambda e:errors.append(e))
        t.on('dialog',lambda dialog:dialog.accept())
        t.goto(url)

        def login(u,pwd='Demo@123'):
            t.fill('[name=login]',u)
            t.fill('[name=password]',pwd)
            t.click('button:text("Sign in")')
            t.wait_for_selector('#logout')

        login('officer')
        t.click('text=Ananya Kulkarni')
        t.wait_for_selector('text=What needs attention')
        expect(t.get_by_text('Decision history',exact=True)).to_have_count(0)
        expect(t.locator('textarea[name=rationale]')).to_have_count(0)
        assert 'R-05' in t.inner_text('body') and 'R-06' in t.inner_text('body')
        t.click('text=Check and continue')
        t.wait_for_selector('text=Still blocked')
        print('PASS officer preview and blocked decision')
        t.click('#logout')
        login('clerk')
        t.click('text=Ananya Kulkarni')
        t.set_input_files('input[type=file] >> nth=0',app.ROOT/'static/sample.pdf')
        t.click('button:text("Upload file")')
        t.wait_for_selector('text=Saved successfully')
        for k in (1,2):
            t.select_option(f'[name=status{k}]','Verified')
        t.click('button:text("Save verification")')
        expect(t.locator('.Verified')).to_have_count(2)
        t.wait_for_selector('text=All required checks passed')
        print('PASS clerk upload and verification')
        t.click('#logout')
        login('officer')
        t.click('text=Ananya Kulkarni')
        t.click('text=Continue to Eligibility')
        t.fill('[name=pcm]','45.00')
        t.click('text=Save scores')
        t.click('text=Continue to Final')
        t.fill('textarea[required]','All checks passed.')
        t.click('button:text("Approve")')
        t.wait_for_selector('text=Final outcome')
        print('PASS exact cutoff, advancement and final approval')
        t.click('#logout')
        login('admin')
        for name in ['Reports','Rule register','Staff accounts','Backups']:
            t.click('nav >> text='+name)
            t.wait_for_selector('h1:text-is("'+('Admission reports' if name=='Reports' else name)+'")')
            if name=='Reports':
                t.click('text=Audit history')
                t.wait_for_selector('h1:text-is("Audit history")')
                t.wait_for_selector('text=All checks passed.')
        t.click('button:text("Create backup")')
        t.click('button:text("Restore")')
        t.wait_for_selector('text=Snapshot restored')
        print('PASS reports, administration, backup and restore')
        t.set_viewport_size({'width':390,'height':840})
        login('applicant')
        t.wait_for_selector('text=Final outcome')
        assert t.evaluate('document.documentElement.scrollWidth')==390
        t.click('#logout')
        t.click('text=Apply as a new student')
        for k,v in dict(name='Sample Student',pcm='76.50',login='sample12',password='Sample123',phone='9876543210').items():
            t.fill(f'[name={k}]',v)
        for name in ['marksheet','identity']:
            t.set_input_files(f'[name={name}]',app.ROOT/'static/sample.pdf')
        assert t.evaluate('document.documentElement.scrollWidth')==390
        # A failed connection should leave both uploads and all fields available.
        t.route('**/api',lambda route: route.abort(),times=1)
        t.click('button:text("Submit application")')
        t.wait_for_selector('text=No response from the server')
        expect(t.locator('[name=pcm]')).to_have_value('76.50')
        t.click('button:text("Submit application")')
        t.wait_for_selector('text=registered.')
        t.wait_for_selector('text=76.50%')
        expect(t.locator('.Uploaded')).to_have_count(2)
        t.click('#logout')
        login('clerk')
        t.click('text=Sample Student')
        t.select_option('[name=status1]','Verified')
        t.select_option('[name=status2]','Rejected')
        t.fill('[name=note2]','Unclear copy')
        t.click('text=Save verification')
        t.wait_for_selector('text=Verification saved')
        t.click('#logout')
        login('sample12','Sample123')
        t.wait_for_selector('text=Unclear copy')
        expect(t.locator('.Verified')).to_have_count(1)
        expect(t.locator('.Rejected')).to_have_count(1)
        print('PASS applicant PCM and both files, clerk review at registration and saved note')
        t.wait_for_selector('text=Edit contact and course details')
        t.click('#logout')
        login('management')
        t.fill('input[name=q]','sample')
        t.click('button:text("Search")')
        t.wait_for_selector('text=Sample Student')
        # The new name also appears in the unfiltered list. Wait for the filter response.
        expect(t.locator('tbody tr')).to_have_count(1)
        expect(t.locator('tbody tr')).to_contain_text('Sample Student')
        with t.expect_download() as info:
            t.click('text=Export CSV')
        assert 'Sample Student' in info.value.path().read_text(encoding='utf-8-sig')
        assert not errors,errors
        print('PASS mobile registration, management filter and CSV download')
        browser.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as directory:
        app.DATA=Path(directory)
        db=app.Register(app.DATA/'register.sqlite')
        db.setup()
        db.db.close()
        server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Web)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            exercise('http://127.0.0.1:'+str(server.server_port))
        finally:
            server.shutdown()
            server.server_close()
