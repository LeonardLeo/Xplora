"""Escaped, offline readiness report, with no raw records or executable content."""
from html import escape
from pathlib import Path
from .risk import prioritise


def _text(value):
    return escape(str(value) if value is not None else "Not assessed",quote=True)


def _table(headers,rows):
    if not rows:
        return "<p>No entries.</p>"
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{_text("Table: "+", ".join(headers))}"><table style="min-width:{max(300,len(headers)*110)}px"><thead><tr>'+
            "".join('<th scope="col">'+_text(c)+'</th>' for c in headers)+'</tr></thead><tbody>'+
            "".join('<tr>'+"".join('<td>'+_text(c)+'</td>' for c in row)+'</tr>' for row in rows)+
            '</tbody></table></div>')


def _measure(value,metric):
    if value is None:
        return "Not assessed"
    return f"{value:,}" if metric=="minimum_rows" else f"{value:.2%}"


def readiness_html(record,path=None):
    from .readiness import verify_record
    if not verify_record(record):
        raise ValueError("Inconsistent readiness record")
    events=record["events"]
    # Only the last verification describes the verified dataset. Pending
    # proposals and later changes must never be represented as verified.
    verified=next((e["details"] for e in reversed(events) if e["stage"]=="verify"),None)
    current=record["verification_current"] and verified is not None
    assessment=verified["after"] if current else None
    status=_text(record["status"].replace("_"," ").upper())
    if assessment is not None:
        priority=prioritise(assessment)
        rows=[(r["id"],r["metric"].replace("_"," "),r["severity"],_measure(r["observed"],r["metric"]),_measure(r["limit"],r["metric"]),r["outcome"]) for r in assessment["rules"]]
        summary=f'<p>{priority["passed"]} passed · {priority["failed"]} failed · {priority["unassessed"]} unassessed</p>'
        rules=('<div class="assurance-summary"><div><span>Passed</span><strong class="assurance-pass">'+str(priority["passed"])+'</strong></div>'
               '<div><span>Failed</span><strong class="assurance-fail">'+str(priority["failed"])+'</strong></div>'
               '<div><span>Unassessed</span><strong>'+str(priority["unassessed"])+'</strong></div>'
               '<div><span>Verified status</span><strong>'+status+'</strong></div></div>'
               '<p class="muted">Rule outcomes refer to the verified snapshot. Select columns or export the table to examine the detailed evidence.</p>'+
               _table(["Rule","Metric","Severity","Observed","Limit","Outcome"],rows))
        risks=_table(["Rule","Priority","Reason","Next step"],[(r["id"],r["priority"].replace("_"," "),r["reason"] or r["rationale"] or "Declared rule not satisfied",r["next_step"]) for r in priority["issues"]])
    else:
        summary="<p>Current data has not been verified.</p>"
        rules=risks="<p>Verification required; earlier assessments are not shown as current.</p>"
    if assessment is not None:
        before_rows=verified["before"]["rows_checked"]
        after_rows=verified["after"]["rows_checked"]
        removed=before_rows-after_rows
        ratio=removed/before_rows if before_rows else 0
        impact=('<div class="impact-story"><div class="impact-count"><span>Source records</span><strong>'+f"{before_rows:,}"+'</strong></div>'
                '<div class="impact-arrow" aria-hidden="true">→</div><div class="impact-count"><span>Verified records</span><strong>'+f"{after_rows:,}"+'</strong></div>'
                '<div class="impact-count"><span>Net rows removed</span><strong>'+f"{removed:,}"+'</strong><small>'+f"{ratio:.2%} of source"+'</small></div></div>'
                '<div class="status-transition"><span>Policy before: <b>'+_text(verified["before"]["status"])+'</b></span><span>Policy after: <b>'+_text(verified["after"]["status"])+'</b></span></div>'
                '<p class="muted">A change in row count is not proof that every rule now passes.</p>')
        impact+=_table(["Measure","Original","Verified"],[
            ("Rows",verified["before"]["rows_checked"],verified["after"]["rows_checked"]),
            ("Policy status",verified["before"]["status"],verified["after"]["status"])])
        impact+='<h3>Missingness transitions</h3>'+_table(["Field","Original","Verified"],[
            (x["column"],_measure(x["before"],"missing_fraction"),_measure(x["after"],"missing_fraction"))
            for x in verified["changes_in_missing_fraction"] if x["before"]!=x["after"]])
    else:
        impact="<p>No current verification.</p>"
    if assessment is not None:
        comparison=verified.get("distribution_comparison", {})
        field_rows=[]
        for field in comparison.get("shared_columns", []):
            dist=field["distribution"]
            metric=next((key for key in ("ks_distance","total_variation_distance") if key in dist),None)
            field_rows.append((field["column"],_measure(field["reference_missing_fraction"],"missing_fraction"),
                _measure(field["current_missing_fraction"],"missing_fraction"),
                "Changed" if field["dtype_changed"] else "Unchanged",
                metric.replace("_"," ") if metric else dist.get("status","Not assessed"),
                f'{dist[metric]:.4f}' if metric and dist[metric] is not None else "Not assessed"))
        charts=[]
        for field in sorted(comparison.get("shared_columns", []),key=lambda f: -abs(f["missing_fraction_change"] or 0)):
            before=field["reference_missing_fraction"]
            after=field["current_missing_fraction"]
            if before is None or after is None or before==after:
                continue
            def missing_bar(label,value,css):
                return ('<div class="decision-bar"><span>'+label+'</span><strong>'+_text(f"{value:.2%}")+
                        '</strong><div class="decision-track"><div class="'+css+'" style="width:'+str(value*100)+'%"></div></div></div>')
            charts.append('<article class="decision-option"><h4>'+_text(field["column"])+'</h4>'+
                          missing_bar("Source missing",before,"source-bar")+missing_bar("Verified missing",after,"verified-bar")+
                          '<p>Change: '+_text(f"{(after-before)*100:+.2f} percentage points")+'</p></article>')
        impact+='<h3>Verified completeness changes</h3><p class="muted">Both bars use the same 0 to 100% scale. Completeness alone does not establish correctness.</p>'+(
            '<div class="decision-options">'+"".join(charts[:12])+'</div>' if charts else '<p>No comparable missingness changes.</p>')
        if len(charts)>12:
            impact+='<p>Showing 12 largest absolute changes. All comparable fields are listed below.</p>'
        impact+='<h3>Verified distribution and schema changes</h3><p>'+_text(comparison.get("warning","No distribution comparison recorded."))+'</p>'
        impact+='<p>Distribution sample rows: '+_text(comparison.get("reference_distribution_rows"))+' before, '+_text(comparison.get("current_distribution_rows"))+' after.</p>'
        impact+='<p>Added fields: '+_text(", ".join(comparison.get("added_columns", [])) or "None")+' | Removed fields: '+_text(", ".join(comparison.get("removed_columns", [])) or "None")+'</p>'
        impact+=_table(["Field","Source missing","Verified missing","Type","Distance measure","Distance"],field_rows)
    def event_detail(event):
        d=event["details"]
        if event["stage"]=="prepare":
            return f'{len(d["approved_ids"])} operation(s) approved; cumulative row loss {d["cumulative_row_loss_fraction"]:.2%}'
        if event["stage"]=="decide":
            return f'{len(d["changes"])} proposed operation(s)'
        if event["stage"]=="verify":
            return "Policy "+d["after"]["status"].replace("_"," ")
        if event["stage"]=="preview":
            return f'{len(d["selected_ids"])} operation(s) previewed'
        return "Recorded"
    trail=_table(["Sequence","Stage","Summary","Event checksum"],[(e["sequence"],e["stage"].replace("_"," "),event_detail(e),e["hash"]) for e in events])
    latest=events[-5:]
    timeline='<div class="audit-timeline" aria-label="Latest recorded events">'+''.join(
        '<article class="audit-event"><div class="event-number">'+_text(e["sequence"])+'</div><div><span class="event-stage">'+_text(e["stage"].replace("_"," "))+'</span><p>'+_text(event_detail(e))+'</p><small>Checksum: '+_text(e["hash"][:12])+'…</small></div></article>'
        for e in reversed(latest))+'</div>' if latest else '<p>No events recorded.</p>'
    approval_rows=[]
    for e in events:
        if e["stage"]=="prepare":
            d=e["details"]
            approval_rows.append([str(e["sequence"]),", ".join(d["approved_ids"]),d["approved_by"],d["reason"],f'{d["cumulative_row_loss_fraction"]:.2%}'])
    if approval_rows:
        a=approval_rows[-1]
        approval_summary=('<div class="approval-record"><div class="approval-label">LATEST RECORDED APPROVAL · EVENT '+_text(a[0])+'</div>'
                          '<h3>'+_text(a[1])+'</h3><p>'+_text(a[3])+'</p><div class="approval-meta"><span>Recorded approver <b>'+_text(a[2])+'</b></span><span>Cumulative row loss <b>'+_text(a[4])+'</b></span></div>'
                          '<p class="muted">Recorded approver identity is not independently authenticated.</p></div>')
    else:
        approval_summary='<p>No approved operations recorded.</p>'
    approval_summary+=_table(["Event","Approved operations","Recorded approver","Reason","Cumulative row loss"],approval_rows)
    pending="<p>A proposed change plan remains pending.</p>" if record["pending_plan"] else "<p>No pending change plan.</p>"
    lifecycle_rows=[]
    for event in events:
        d=event["details"]
        stage=event["stage"]
        if stage=="decide":
            lifecycle_rows.append((event["sequence"],"Proposed",d.get("plan_id"),", ".join(c["id"] for c in d["changes"]),"Not applied"))
        elif stage in ("preview","compare_previews"):
            for alternative in ([d] if stage=="preview" else d["alternatives"]):
                lifecycle_rows.append((event["sequence"],"Previewed",d.get("plan_id"),", ".join(alternative["selected_ids"]),alternative["policy_after"]["status"]))
        elif stage=="prepare":
            lifecycle_rows.append((event["sequence"],"Approved and applied",d.get("plan_id"),", ".join(d["approved_ids"]),"Verification required"))
        elif stage=="verify":
            lifecycle_rows.append((event["sequence"],"Verified",None,"Dataset snapshot",d["after"]["status"]))
    lifecycle=('<p class="muted">Historical events in sequence. A preview is not approval, and an earlier verification does not establish current readiness.</p>'+
               _table(["Event","Decision state","Plan","Operations","Recorded outcome"],lifecycle_rows))
    comparison_blocks=[]
    for event in events:
        if event["stage"] not in ("preview","compare_previews"):
            continue
        details=event["details"]
        alternatives=[details] if event["stage"]=="preview" else details["alternatives"]
        cards=[]
        for item in alternatives:
            comparison=item["comparison"]
            policy=prioritise(item["policy_after"])
            name=item.get("name","Exact-subset preview")
            heading=f'{name} | Event {event["sequence"]}'
            fields=[]
            for field in comparison["shared_columns"]:
                dist=field["distribution"]
                metric=next((k for k in ("ks_distance","total_variation_distance") if k in dist),None)
                fields.append((field["column"],_measure(field["reference_missing_fraction"],"missing_fraction"),
                    _measure(field["current_missing_fraction"],"missing_fraction"),
                    metric.replace("_"," ") if metric else dist.get("status","Not assessed"),
                    f'{dist[metric]:.4f}' if metric and dist[metric] is not None else "Not assessed"))
            cards.append('<details><summary>'+_text(heading)+'</summary><div class="detail">'+
                '<p>Operations: '+_text(", ".join(item["selected_ids"]) or "None")+'</p>'+
                '<div class="assurance-summary">'+''.join('<div><span>'+_text(label)+'</span><strong>'+_text(value)+'</strong></div>' for label,value in [
                    ("Preview outcome",item["policy_after"]["status"]),("Row loss",f'{item["row_loss_fraction"]:.2%}'),
                    ("Within row-loss limit","Yes" if item["within_row_loss_limit"] else "No"),
                    ("Failed rules",policy["failed"])])+'</div>'+
                _table(["Measure","Before","Preview"],[("Rows",comparison["reference_rows"],comparison["current_rows"]),
                    ("Distribution sample rows",comparison["reference_distribution_rows"],comparison["current_distribution_rows"])])+
                '<p>Added fields: '+_text(", ".join(comparison["added_columns"]) or "None")+
                ' | Removed fields: '+_text(", ".join(comparison["removed_columns"]) or "None")+'</p>'+
                _table(["Field","Missing before","Missing after","Distance measure","Distance"],fields)+
                '<p class="muted">'+_text(comparison["warning"])+'</p></div></details>')
        overview_cards=[]
        for item in alternatives:
            comp=item["comparison"]
            counts=prioritise(item["policy_after"])
            before=comp["reference_rows"]
            after=comp["current_rows"]
            # Common baseline within this event; bars use the largest row count.
            scale=max(1,*(max(v["comparison"]["reference_rows"],v["comparison"]["current_rows"]) for v in alternatives))
            def bar(label,value):
                return ('<div class="decision-bar"><span>'+_text(label)+'</span><strong>'+_text(f"{value:,}")+
                        '</strong><div class="decision-track"><div style="width:'+str(100*value/scale)+'%"></div></div></div>')
            overview_cards.append('<article class="decision-option"><h4>'+_text(item.get("name","Exact-subset preview"))+
                '</h4><p class="decision-outcome">'+_text(item["policy_after"]["status"].replace("_"," "))+'</p>'+
                bar("Baseline rows",before)+bar("Preview rows",after)+
                '<p>Row loss: <b>'+_text(f'{item["row_loss_fraction"]:.2%}')+'</b> | Limit: '+
                _text("within" if item["within_row_loss_limit"] else "exceeded")+'</p>'+
                '<p>Rules: '+_text(f'{counts["passed"]} passed, {counts["failed"]} failed, {counts["unassessed"]} unassessed')+'</p></article>')
        comparison_blocks.append('<h3>Preview event '+_text(event["sequence"])+'</h3><div class="decision-options">'+
                                 "".join(overview_cards)+'</div>'+"".join(cards))
    comparisons='<p class="muted">Recorded dry runs only. Alternatives in the same comparison event share a baseline. Different events may not. No alternative is selected or applied here.</p>'+("".join(comparison_blocks) or "<p>No treatment previews recorded.</p>")
    content=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Xplora readiness report</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2f6f9;color:#18324a;font:15px/1.6 system-ui,sans-serif}}main{{max-width:1050px;margin:auto;padding:28px 18px}}section{{background:white;padding:20px;border:1px solid #dae3eb;border-radius:12px;margin:16px 0}}h1{{font-size:clamp(26px,4vw,34px);line-height:1.15;margin:8px 0}}h2{{font-size:21px;margin:0 0 14px}}.status{{font-size:24px;font-weight:700;display:inline-block;padding:8px 14px;border:1px solid #b5c8d5;border-radius:8px;background:#fff}}.status-blocked{{color:#8c2631;background:#fff1f1;border-color:#e2b7bb}}.status-passed{{color:#176346;background:#eef8f1;border-color:#b2d9bf}}.status-review_required,.status-verification_required{{color:#785112;background:#fff8e7;border-color:#e2cd9c}}.scroll-note{{display:none;color:#526779;font-size:13px}}.scroll{{overflow:auto;max-width:100%}}table{{width:100%;border-collapse:collapse;table-layout:auto}}th,td{{text-align:left;border-bottom:1px solid #dae3eb;padding:9px;vertical-align:top;overflow-wrap:anywhere}}th{{background:#edf3f7;white-space:nowrap}}td:first-child{{min-width:105px}}a{{color:#176c82}}:focus-visible{{outline:3px solid #176c82;outline-offset:2px}}p{{overflow-wrap:anywhere}}.mono{{font-family:monospace;overflow-wrap:anywhere}}@media(max-width:520px){{main{{padding:12px}}section{{padding:12px}}.scroll-note{{display:block}}}}
.assurance-summary,.impact-story{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:0 0 16px}}.assurance-summary>div,.impact-count{{padding:14px 12px;border-top:3px solid #a34c2f;background:#f0ede8;min-width:0}}.assurance-summary span,.impact-count span{{display:block;color:#5b5c62;font-size:12px}}.assurance-summary strong,.impact-count strong{{display:block;font-size:clamp(19px,2.7vw,30px);line-height:1.25;margin-top:6px;overflow-wrap:anywhere}}.assurance-pass{{color:#286047}}.assurance-fail{{color:#a13f2b}}.impact-story{{grid-template-columns:minmax(0,1fr) 38px minmax(0,1fr) minmax(0,1fr)}}.impact-arrow{{align-self:center;font-size:29px;text-align:center;color:#a34c2f}}.impact-count small{{font-size:12px;color:#5b5c62}}.status-transition{{display:flex;flex-wrap:wrap;gap:15px;background:#f0ede8;padding:11px 14px;border-left:3px solid #a34c2f;font-size:13px}}.status-transition b{{text-transform:capitalize}}.audit-timeline{{display:grid;gap:0;border-top:1px solid #dfdbd4}}.audit-event{{display:grid;grid-template-columns:44px minmax(0,1fr);gap:10px;border-bottom:1px solid #dfdbd4;padding:11px 0}}.event-number{{width:34px;height:34px;display:grid;place-items:center;border:1px solid #b9a99d;color:#8d452d;font-weight:700}}.event-stage{{font-weight:700;text-transform:capitalize}}.audit-event p{{margin:2px 0;font-size:13px}}.audit-event small{{color:#5b5c62;font-family:monospace}}.approval-record{{border-left:4px solid #a34c2f;padding:14px 16px;background:#f0ede8;margin-bottom:16px}}.approval-label{{font-size:11px;font-weight:750;letter-spacing:.09em;color:#874126}}.approval-record h3{{margin:8px 0!important;font-size:21px!important}}.approval-meta{{display:flex;gap:14px;flex-wrap:wrap;border-top:1px solid #c9c4ba;padding-top:10px;margin-top:12px}}.approval-meta span{{font-size:12px;color:#5b5c62}}.approval-meta b{{display:block;color:#262a30;font-size:15px}}@media(max-width:760px){{.assurance-summary{{grid-template-columns:repeat(2,minmax(0,1fr))}}.impact-story{{grid-template-columns:1fr 25px 1fr}}.impact-story .impact-count:last-child{{grid-column:1/-1}}.impact-count{{padding:10px 8px}}}}.decision-options{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:14px;margin:16px 0 24px}}.decision-option{{border:1px solid #c9c4ba;border-top:4px solid #a34c2f;padding:16px;background:#fff;min-width:0}}.decision-option h4{{margin:0;font-size:18px;overflow-wrap:anywhere}}.decision-outcome{{text-transform:capitalize;font-weight:700;color:#743c29}}.decision-bar{{display:grid;grid-template-columns:1fr auto;gap:4px;font-size:13px;margin:10px 0}}.decision-track{{grid-column:1/-1;height:8px;background:#e7e1d9}}.decision-track div{{height:100%;background:#a34c2f}}.decision-option p{{font-size:13px}} 
.decision-track .source-bar{{background:#596579}}.decision-track .verified-bar{{background:#a34c2f}}</style></head><body><main><header><h1>Xplora readiness report</h1><p>{_text(record["purpose"])}</p><p class="status status-{_text(record["status"])}">{status}</p>{summary}{pending}<nav aria-label="Report sections"><a href="#rules">Rules</a> · <a href="#priorities">Priorities</a> · <a href="#impact">Impact</a> · <a href="#audit">Audit</a></nav><p class="scroll-note">Tables scroll horizontally. Focus a table region to scroll using the keyboard.</p></header>
<section id="comparison"><h2>Treatment comparison evidence</h2>{comparisons}</section><section id="lifecycle"><h2>Treatment decision ledger</h2>{lifecycle}</section><section id="rules"><h2>Verified policy outcomes</h2>{rules}</section><section id="priorities"><h2>Unresolved priorities</h2>{risks}<p>Priority is based on declared rule severity and evidence state, not a quantitative estimate of harm.</p></section><section id="impact"><h2>Verified transformation impact</h2>{impact}</section><section id="audit"><h2>Decision history</h2><h3>Latest recorded events</h3>{timeline}<h3>Complete decision history</h3>{trail}<p>Record checksum</p><p class="mono">{_text(record["record_hash"])}</p></section><section id="approvals"><h2>Recorded approvals</h2>{approval_summary}</section><section><h2>Scope and limitations</h2><p>{_text(record["limitations"])}</p><p>Passing the declared rules does not guarantee fitness for every purpose. This report may contain sensitive metadata.</p></section></main></body></html>"""
    if path is not None:
        with Path(path).open("x",encoding="utf-8") as out:
            out.write(content)
    return content


def readiness_interactive_html(record,path=None):
    """Export the verified readiness report using the dedicated readiness workspace."""
    static=readiness_html(record)
    from .readiness_workspace import render_workspace
    last=next((e["details"] for e in reversed(record["events"]) if e["stage"]=="verify"),None)
    metrics=[{"label":"Current status","value":record["status"].replace("_"," ").title()},
             {"label":"Decision events","value":len(record["events"])},
             {"label":"Pending plan","value":"Yes" if record["pending_plan"] else "No"}]
    if record["verification_current"] and last:
        p=prioritise(last["after"])
        metrics += [{"label":"Rules passed","value":p["passed"]},{"label":"Failed","value":p["failed"]},{"label":"Unassessed","value":p["unassessed"]}]
    overview=[]
    if record["verification_current"] and last:
        count=p["rules_total"]
        overview.append({"title":"Verified policy outcomes","description":"Last verification of the current dataset. Overall status also accounts for pending plans.",
                         "rows":[{"label":k.title(),"value":str(p[k]),"fraction":p[k]/count if count else 0} for k in ("passed","failed","unassessed")],
                         "panel":"rules"})
        overview.append({"title":"Unresolved priorities","description":"Ordered by declared severity and evidence state.",
                         "rows":[{"label":r["id"],"value":r["priority"].replace("_"," ")} for r in p["issues"][:5]],
                         "panel":"priorities"})
        before_rows=last["before"]["rows_checked"]
        after_rows=last["after"]["rows_checked"]
        overview.append({"title":"Verified transformation impact","description":"Source and prepared data from the latest verification. Rows removed do not imply all rules are satisfied.",
                         "rows":[{"label":"Original rows","value":f"{before_rows:,}"},
                                 {"label":"Prepared rows","value":f"{after_rows:,}"},
                                 {"label":"Rows removed","value":f"{before_rows-after_rows:,}"},
                                 {"label":"Policy before","value":last["before"]["status"].replace("_"," ")},
                                 {"label":"Policy after","value":last["after"]["status"].replace("_"," ")}],
                         "panel":"impact"})
    else:
        overview.append({"title":"Verification required","description":"No current verification is available. Review and verify the current data before relying on rule outcomes.","rows":[],"panel":"rules"})
    overview.insert(0, {"title":"Treatment decision ledger","description":"Trace proposals, previews, applied operations and verification in their recorded sequence.","rows":[{"label":"Current verification","value":"Current" if record["verification_current"] else "Required"},{"label":"Pending plan","value":"Yes" if record["pending_plan"] else "No"}],"panel":"lifecycle"})
    # Separate historical evidence and decisions from current verification.
    evidence=[]
    proposals=[]
    treatments=[]
    approvals=[]
    for event in record["events"]:
        d=event["details"]
        seq=str(event["sequence"])
        if event["stage"]=="discover":
            for f in (d.get("investigation_findings") or {}).get("findings",[]):
                evidence.append([seq,f["code"].replace("_"," "),", ".join(f["columns"]),f["evidence_path"],f["recommendation"]])
        elif event["stage"]=="decide":
            for c in d["changes"]:
                proposals.append([seq,c["id"],c["operation"],str(c.get("column") or "Row operation"),c["reason"],", ".join(c["addresses"]),", ".join(c["evidence"])])
        elif event["stage"] in ("preview","compare_previews"):
            items=[d] if event["stage"]=="preview" else d["alternatives"]
            for item in items:
                treatments.append([seq,str(item.get("name","Exact-subset preview")),", ".join(item["selected_ids"]),
                                   f'{item["row_loss_fraction"]:.2%}',item["policy_after"]["status"]])
        elif event["stage"]=="prepare":
            approvals.append([seq,", ".join(d["approved_ids"]),d["approved_by"],d["reason"],f'{d["cumulative_row_loss_fraction"]:.2%}'])
    extras=[
        {"id":"evidence","label":"Historical investigation evidence","columns":["Event","Finding","Fields","Evidence path","Suggested investigation"],"rows":evidence},
        {"id":"proposals","label":"Change proposals","columns":["Event","Operation ID","Operation","Field","Reason","Rules addressed","Evidence hashes"],"rows":proposals},
        {"id":"treatments","label":"Treatment previews","columns":["Event","Alternative","Selected operations","Row loss","Preview policy outcome"],"rows":treatments},

    ]
    content=render_workspace(static,title="Xplora · Readiness",subtitle=record["purpose"],metrics=metrics,summary=record,
                             extra_panels=extras,overview=overview)
    if path is not None:
        with Path(path).open("x",encoding="utf-8") as out:
            out.write(content)
    return content
