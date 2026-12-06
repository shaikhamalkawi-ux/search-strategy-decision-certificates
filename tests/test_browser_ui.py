#!/usr/bin/env python3
"""Optional Chromium end-to-end smoke test; requires Playwright and a Chromium installation."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile, json, sys, subprocess, os
ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'reproduction'/'primary'/'decision_tool'/'tool'
with tempfile.TemporaryDirectory() as work, sync_playwright() as p:
    chrome=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    page=chrome.new_page(accept_downloads=True,viewport={'width':1280,'height':1000});errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content((ROOT/'index.html').read_text(),wait_until='load')
    page.locator('#example').click(); assert page.locator('#status').inner_text()=='HOLD'; assert page.locator('#suggestion').inner_text()=='E'
    assert page.locator('#regret').inner_text()=='1'
    page.locator('#demoLabel').click();assert page.locator('#suggestion').inner_text()=='F'
    page.locator('#demoLabel').click();assert page.locator('#status').inner_text()=='CERTIFIED';assert page.locator('#regret').inner_text()=='0';assert page.locator('#added').inner_text()=='2';assert page.locator('#unknown').inner_text()=='1';assert 'expanded' in page.locator('#explain').inner_text()
    secure=page.evaluate('Boolean(globalThis.crypto?.subtle)')
    if secure:
        with page.expect_download() as info:page.locator('#export').click()
        packet=Path(work)/'certificate.json';info.value.save_as(packet)
        verify=subprocess.run([sys.executable,str(TOOL/'verify_packet.py'),str(packet)],capture_output=True,text=True,check=True)
        assert 'PASS' in verify.stdout
    else:
        page.locator('#export').click();assert 'HTTPS' in page.locator('#error').inner_text()
    with page.expect_download() as info:page.locator('#exportInput').click()
    inputfile=Path(work)/'input.json';info.value.save_as(inputfile);data=json.loads(inputfile.read_text());assert len(data['known'])==6
    page.screenshot(path=str(Path(work)/'desktop.png'),full_page=True)
    page.locator('#editExample').click();page.locator('#identity').check();page.locator('#start').click();assert page.locator('#status').inner_text()=='CERTIFIED'
    page.locator('#reset').click();page.locator('#plans').fill('original: A,A\nother: A,B');page.locator('#start').click();assert 'unique ASCII' in page.locator('#error').inner_text()
    page.set_viewport_size({'width':390,'height':844});page.locator('#example').click();assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1');page.screenshot(path=str(Path(work)/'mobile.png'),full_page=True)
    assert not errors,errors
    print(json.dumps({'status':'PASS','guided_example':'HOLD -> E=1 -> F=1 -> CERTIFIED expanded; regret 0, one unknown','secure_context_packet_export_tested':secure,'input_download_tested':True,'scope':'DOM smoke test using local HTML injected into a blank browser page; HTTPS deployment not tested.','identity_mode':True,'duplicate_input_rejected':True,'mobile_horizontal_overflow':False,'browser_page_errors':errors},indent=2));chrome.close()
