"""Inspect actual offline readiness report in Chromium."""
import json
import os
from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright
from xplora import Readiness,AcceptanceRule,ContractRule,Change


def main():
    output=Path("results/readiness-browser")
    output.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame({"id":[1,1,2],"amount":[1.,1.,None]})
    w=Readiness(frame,purpose="Controlled readiness <fixture>",max_row_loss_fraction=.5,
                rules=[ContractRule("unique","unique_key",("id",)),
                       AcceptanceRule("amount","missing_fraction",0.,"amount")])
    w.verify()
    plan=w.propose([Change("dedupe","drop_duplicates","confirmed fixture duplicate")])
    w.preview(plan_id=plan,selected_ids=["dedupe"])
    w.prepare(plan_id=plan,approved_ids=["dedupe"],approved_by="fixture",reason="test")
    w.verify()
    path=output/"readiness.html"
    w.to_html(path)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for width,height in [(1440,900),(390,844)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            external=[]
            page.on("request",lambda r: external.append(r.url) if r.url.startswith(("http://","https://")) else None)
            page.goto(path.resolve().as_uri())
            assert page.get_by_role("heading",name="Xplora readiness report").is_visible()
            assert page.locator("header .status").get_by_text("BLOCKED",exact=True).is_visible()
            assert page.get_by_text("1 passed · 1 failed · 0 unassessed",exact=True).is_visible()
            page.get_by_role("link",name="Priorities").focus()
            page.keyboard.press("Enter")
            assert page.get_by_role("heading",name="Unresolved priorities").is_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
            assert page.get_by_role("heading",name="Verified transformation impact").is_visible()
            if width==390:
                assert page.locator("#rules .scroll").evaluate("(n) => n.scrollWidth > n.clientWidth")
                assert page.locator("#rules th").first.evaluate("(n) => n.getBoundingClientRect().height < 60")
            assert not external
            page.screenshot(path=str(output/f"readiness-{width}.png"),full_page=True)
            page.add_script_tag(path=os.environ["XPLORA_AXE_JS"])
            result=page.evaluate("async () => await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})")
            violations=[{"id":v["id"],"impact":v["impact"]} for v in result["violations"]]
            (output/f"accessibility-{width}.json").write_text(json.dumps(violations,indent=2),encoding="utf-8")
            print(f"Readiness accessibility {width}px: {violations}")
            assert not violations,violations
            page.close()
        browser.close()


if __name__=="__main__":
    main()
