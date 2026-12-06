#!/usr/bin/env python3
"""Enhanced dashboard checks, using DOM injection in local Chromium (not live deployment)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile, json, sys, subprocess, os, csv
ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'reproduction'/'primary'/'decision_tool'/'tool'
HTML=(ROOT/'index.html').read_text()
assert (ROOT/'index.html').read_bytes()==(ROOT/'docs/index.html').read_bytes()
with tempfile.TemporaryDirectory() as work, sync_playwright() as p:
    work=Path(work);chrome=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);ctx=chrome.new_context(accept_downloads=True,viewport={'width':1280,'height':1000});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(HTML,wait_until='load');secure=page.evaluate('Boolean(globalThis.crypto?.subtle)')
    page.locator('#example').click();assert page.locator('#status').inner_text()=='HOLD';assert page.locator('#totalJudgments').inner_text()=='4';assert page.locator('#progressText').inner_text()=='4 / 7 (57.1%)';assert page.locator('#history tr').count()==1;assert page.locator('#intervals .interval-row').count()==4
    assert page.locator('#undo').is_disabled();page.locator('#demoLabel').click();assert page.locator('#suggestion').inner_text()=='F';assert page.locator('#history tr').count()==2
    page.locator('#demoLabel').click();assert page.locator('#status').inner_text()=='CERTIFIED';assert page.locator('#regret').inner_text()=='0';assert page.locator('#unknown').inner_text()=='1';assert page.locator('#progressText').inner_text()=='6 / 7 (85.7%)';assert page.locator('#totalJudgments').inner_text()=='6';assert page.locator('#history tr').count()==3
    # Export independently verifiable original packet, comparison and history.
    def dl(id,name):
        with page.expect_download() as info:page.locator('#'+id).click()
        file=work/name;info.value.save_as(file);return file
    if secure:
        packet=dl('export','packet.json');assert 'PASS' in subprocess.run([sys.executable,str(TOOL/'verify_packet.py'),str(packet)],capture_output=True,text=True,check=True).stdout
    else:
        page.locator('#export').click();assert 'HTTPS' in page.locator('#error').inner_text()
    inp=dl('exportInput','input.json');assert len(json.loads(inp.read_text())['known'])==6
    comp=list(csv.DictReader(dl('exportComparison','compare.csv').open()));assert len(comp)==4;sel=[x for x in comp if x['selected']=='true'];assert len(sel)==1 and sel[0]['list']=='expanded' and sel[0]['lower_positives']==sel[0]['upper_positives']=='3' and sel[0]['upper_loss_vs_incumbent']=='-1';assert sel[0]['worst_case_regret']=='0'
    h=list(csv.DictReader(dl('exportHistory','history.csv').open()));assert [r['record_id'] for r in h]==['Initial','E','F'];assert h[-1]['status']=='CERTIFIED'
    page.locator('#undo').click();assert page.locator('#status').inner_text()=='HOLD';assert page.locator('#history tr').count()==2;assert page.locator('#suggestion').inner_text()=='F';page.locator('#demoLabel').click();assert page.locator('#status').inner_text()=='CERTIFIED'
    page.locator('#completeExample').click();assert page.locator('#status').inner_text()=='CERTIFIED' and page.locator('#added').inner_text()=='2';assert page.locator('#history tr').count()==3
    page.screenshot(path='/tmp/kw_dashboard_desktop.png',full_page=True)
    # Simulate print button without an OS print dialog; confirm details become visible.
    page.evaluate("window.print=()=>{window.__printCalled=[...document.querySelectorAll('#comparison details')].every(x=>x.open)}");page.locator('#print').click();assert page.evaluate('window.__printCalled===true');assert not page.locator('#comparison details').first.get_attribute('open')
    page.emulate_media(media='print');assert page.locator('#printMeta').is_visible();assert not page.locator('#start').is_visible();page.emulate_media(media='screen')
    page.locator('#editExample').click();page.locator('#identity').check();page.locator('#start').click();assert page.locator('#eligibleLists').inner_text()=='1 / 4';assert page.locator('#status').inner_text()=='CERTIFIED';assert page.locator('#rows .ineligible').count()==3
    # Formula-safe CSV cells; legitimate input with formula-like ASCII name.
    page.locator('#editExample').click();page.locator('#plans').fill('=1+1: A,B,C,D\nexpanded: A,E,F,D');page.locator('#start').click();comp=list(csv.DictReader(dl('exportComparison','formula.csv').open()));assert comp[0]['list']=="'=1+1"
    page.locator('#reset').click();assert page.locator('#print').is_disabled() and page.locator('#undo').is_disabled();assert page.locator('#history tr').count()==1
    page.set_viewport_size({'width':390,'height':844});page.locator('#completeExample').click();assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1');page.screenshot(path='/tmp/kw_dashboard_mobile.png',full_page=True)
    assert not errors,errors
    print(json.dumps({'status':'PASS','secure_context_packet_verified_by_original_python':secure,'insecure_context_error_tested':not secure,'comparison_csv':True,'history_csv':True,'formula_like_csv_identifier_escaped':True,'undo_and_replay':True,'complete_example':True,'coverage_progress':True,'intervals_and_identity_filter':True,'print_button_and_print_styles':True,'mobile_horizontal_overflow':False,'browser_page_errors':errors,'scope':'Actual Chromium with local DOM injection; secure-context export only if available; no live-host verification.'},indent=2));chrome.close()
