from pathlib import Path
import json
import csv
import os
import pandas as pd
from playwright.sync_api import sync_playwright
from xplora import Policy,AcceptanceRule,Change

def main():
    out=Path("results/interactive");out.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame({f"field_{i:03}":[None,1.,2.] if i%4==0 else [1.,2.,3.] for i in range(200)})
    policy=Policy("fixture","1","Monthly data export verification",tuple(AcceptanceRule(f"coverage-{i:03}","missing_fraction",0.,c) for i,c in enumerate(frame)))
    w=policy.start(frame)
    for i in range(12):
        w.diagnose()
    w.verify()
    path=out/"readiness.html";w.to_interactive_html(path)
    long=Policy("history","1","Long audit fixture",(AcceptanceRule("rows","minimum_rows",1),)).start(pd.DataFrame({"x":[1]}))
    for _ in range(9998):long.diagnose()
    long.verify()
    long_path=out/"long-history.html";long.to_interactive_html(long_path)
    decision=Policy("decision","1","Treatment comparison fixture",(AcceptanceRule("coverage","missing_fraction",0.,"amount"),)).start(pd.DataFrame({"amount":[1.,None,3.,4.],"label":[" a ","b","c","d"]}))
    plan=decision.propose([Change("fill","fill","Fixture replacement","amount",2.),Change("strip","strip_text","Fixture label cleanup","label")])
    decision.compare_previews(plan_id=plan,alternatives={"Clean labels only":["strip"],"Fill missing":["fill"]})
    decision.preview(plan_id=plan,selected_ids=["fill"])
    decision.prepare(plan_id=plan,approved_ids=["fill"],approved_by="fixture owner",reason="Controlled test")
    decision.verify()
    decision_path=out/"decision.html";decision.to_interactive_html(decision_path)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for width,height in [(1440,900),(390,844),(320,740)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            errors=[];external=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto(path.resolve().as_uri())
            assert page.get_by_role("heading",name="Verified policy outcomes",exact=True).is_visible()
            page.screenshot(path=str(out/f"overview-{width}.png"))
            def nav(name):
                if width<=760:page.locator(".mobile-nav select").select_option(label=name)
                else:page.locator(".sidebar").get_by_role("button",name=name,exact=True).click()
            nav("Verified policy outcomes")
            assert page.locator(".result-card" if width<=760 else "tbody tr").count()==(5 if width<=760 else 10)
            page.screenshot(path=str(out/f"rules-{width}.png"))
            page.get_by_role("searchbox").fill("coverage-199")
            assert page.locator(".result-card" if width<=760 else "tbody tr").count()==1
            assert "coverage-199" in page.locator(".table-frame").inner_text()
            if width<=760:assert "Outcome" in page.locator(".result-card").inner_text()
            nav("Unresolved priorities")
            nav("Verified policy outcomes")
            assert page.get_by_role("searchbox").input_value()=="coverage-199"
            nav("Unresolved priorities")
            page.screenshot(path=str(out/f"priorities-{width}.png"))
            nav("Decision history")
            assert page.locator(".result-card" if width<=760 else "tbody tr").count()==(5 if width<=760 else 10)
            page.get_by_role("button",name="Next",exact=True).click()
            assert page.locator(".result-card" if width<=760 else "tbody tr").count()==(5 if width<=760 else 4)
            page.screenshot(path=str(out/f"history-{width}.png"))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            if os.environ.get("XPLORA_AXE_JS"):
                page.evaluate(Path(os.environ["XPLORA_AXE_JS"]).read_text(encoding="utf-8"))
                audit=page.evaluate("async () => await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})")
                violations=[{"id":v["id"],"impact":v["impact"]} for v in audit["violations"]]
                (out/f"accessibility-{width}.json").write_text(json.dumps(violations,indent=2),encoding="utf-8")
                print(f"Interactive readiness accessibility {width}: {violations}")
                assert not violations,violations
            assert not errors and not external,(errors,external)
            page.close()
        for width,height in [(1440,900),(768,1024),(390,844),(320,740)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            errors=[];external=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
            page.goto(decision_path.resolve().as_uri())
            def nav_decision(name):
                if width<=760:page.locator(".mobile-nav select").select_option(label=name)
                else:page.locator(".sidebar").get_by_role("button",name=name,exact=True).click()
            assert page.get_by_role("heading",name="Verification gate").is_visible()
            nav_decision("Treatment comparison evidence")
            assert page.locator(".decision-option").count()==3
            assert "Clean labels only" in page.locator(".decision-option").first.inner_text()
            assert "Fill missing" in page.locator(".decision-option").nth(1).inner_text()
            assert "4" in page.locator(".decision-option").last.inner_text()
            page.screenshot(path=str(out/f"comparison-{width}.png"))
            nav_decision("Verified transformation impact")
            assert page.get_by_role("heading",name="Verified completeness changes").is_visible()
            assert "25.00%" in page.locator(".decision-option").inner_text()
            assert "0.00%" in page.locator(".decision-option").inner_text()
            assert page.locator(".compact-evidence-tools").count()>=2
            assert page.get_by_role("searchbox").count()==0
            with page.expect_download() as exported:
                page.get_by_role("button",name="Export table CSV",exact=True).first.click()
            with Path(exported.value.path()).open(encoding="utf-8-sig", newline="") as stream:
                rows=list(csv.reader(stream))
            assert rows[0]==["Measure","Original","Verified"],rows
            assert ["Rows","4","4"] in rows,rows
            page.screenshot(path=str(out/f"verified-impact-{width}.png"))
            nav_decision("Treatment decision ledger")
            assert "Approved and applied" in page.locator(".table-frame").inner_text()
            assert "Previewed" in page.locator(".table-frame").inner_text()
            page.screenshot(path=str(out/f"ledger-{width}.png"))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            assert not errors and not external,(errors,external)
            page.close()
        page=browser.new_page(viewport={"width":1440,"height":900})
        page.goto(long_path.resolve().as_uri())
        page.locator(".sidebar").get_by_role("button",name="Decision history",exact=True).click()
        assert page.locator("tbody tr").count()==10
        assert "10,000" in page.locator(".pager .range").inner_text()
        page.get_by_role("button",name="Last",exact=True).click()
        assert "9,991–10,000" in page.locator(".pager .range").inner_text()
        page.screenshot(path=str(out/"history-10000.png"))
        page.close()
        browser.close()
    print("Readiness workspace browser checks passed")
if __name__=="__main__":main()
