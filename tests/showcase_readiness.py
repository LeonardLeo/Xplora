"""Browser proof of the controlled Wine export: diagnose, approve and verify."""
from pathlib import Path
import base64
from playwright.sync_api import sync_playwright,expect
out=Path("results/showcase")
path=out/"readiness.html"
def capture(page,name):
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
    data=page.screenshot(path=str(out/(name+".jpg")),type="jpeg",quality=86)
    enc=base64.b64encode(data).decode()
    for i in range(0,len(enc),6000):print(f"CAPTURE {name} {i} {enc[i:i+6000]}")
with sync_playwright() as pw:
    b=pw.chromium.launch()
    p=b.new_page(viewport={"width":1440,"height":900})
    errors=[];p.on("pageerror",lambda e:errors.append(str(e)));p.route("http**/*",lambda route:route.abort())
    p.goto(path.resolve().as_uri());expect(p.locator(".status-metric")).to_contain_text("Blocked")
    assert p.locator(".stage-step").count()==6
    expect(p.get_by_role("heading",name="Verified transformation impact",exact=True)).to_be_visible()
    capture(p,"overview")
    def nav(label):p.locator(".sidebar").get_by_role("button",name=label,exact=True).click()
    nav("Verified policy outcomes");expect(p.locator("tbody")).to_contain_text("alcohol-coverage");expect(p.locator("tbody")).to_contain_text("record-key");capture(p,"rules")
    nav("Unresolved priorities");expect(p.locator("tbody")).to_contain_text("alcohol-coverage");capture(p,"priorities")
    nav("Verified transformation impact");expect(p.locator("main")).to_contain_text("178");capture(p,"impact")
    nav("Recorded approvals");expect(p.locator(".approval-record")).to_contain_text("case-study fixture");capture(p,"approvals")
    nav("Decision history");expect(p.locator(".audit-timeline")).to_be_visible();capture(p,"audit")
    p.goto((Path("results/interactive")/"decision.html").resolve().as_uri())
    nav("Treatment comparison evidence");expect(p.locator(".decision-option")).to_have_count(3);capture(p,"comparison")
    nav("Treatment decision ledger");capture(p,"ledger")
    nav("Verified transformation impact");expect(p.locator(".decision-option")).to_contain_text("25.00%");capture(p,"verified-completeness")
    p.close();p=b.new_page(viewport={"width":390,"height":844});p.goto(path.resolve().as_uri());p.goto(path.resolve().as_uri());capture(p,"mobile")
    assert not errors,errors;b.close()
