from pathlib import Path
import json
import pandas as pd
from playwright.sync_api import sync_playwright
from xplora import Policy,AcceptanceRule

def main():
    out=Path("results/interactive");out.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame({f"field_{i:03}":[None,1.,2.] if i%4==0 else [1.,2.,3.] for i in range(200)})
    policy=Policy("fixture","1","Monthly data export verification",tuple(AcceptanceRule(f"coverage-{i:03}","missing_fraction",0.,c) for i,c in enumerate(frame)))
    w=policy.start(frame)
    for i in range(12):
        w.diagnose()
    w.verify()
    path=out/"readiness.html";w.to_interactive_html(path)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for width,height in [(1440,900),(390,844),(320,740)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            errors=[];external=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto(path.resolve().as_uri())
            page.screenshot(path=str(out/f"overview-{width}.png"))
            def nav(name):
                if width<=760:page.locator(".mobile-nav select").select_option(label=name)
                else:page.locator(".sidebar").get_by_role("button",name=name,exact=True).click()
            nav("Verified policy outcomes")
            assert page.locator("tbody tr").count()==10
            page.screenshot(path=str(out/f"rules-{width}.png"))
            page.get_by_role("searchbox").fill("coverage-199")
            assert page.locator("tbody tr").count()==1
            assert "coverage-199" in page.locator("tbody").inner_text()
            nav("Unresolved priorities")
            page.screenshot(path=str(out/f"priorities-{width}.png"))
            nav("Decision history")
            assert page.locator("tbody tr").count()==10
            page.get_by_role("button",name="Next",exact=True).click()
            assert page.locator("tbody tr").count()==4
            page.screenshot(path=str(out/f"history-{width}.png"))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            assert not errors and not external,(errors,external)
            page.close()
        browser.close()
    print("Readiness workspace browser checks passed")
if __name__=="__main__":main()
