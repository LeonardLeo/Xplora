"""Escaped, offline readiness report, with no raw records or executable content."""
from html import escape
from pathlib import Path
from .risk import prioritise


def _text(value):
    return escape(str(value) if value is not None else "Not assessed",quote=True)


def _table(headers,rows):
    if not rows:
        return "<p>No entries.</p>"
    return ('<div class="scroll" tabindex="0" role="region" aria-label="Scrollable results table"><table><thead><tr>'+
            "".join('<th scope="col">'+_text(c)+'</th>' for c in headers)+'</tr></thead><tbody>'+
            "".join('<tr>'+"".join('<td>'+_text(c)+'</td>' for c in row)+'</tr>' for row in rows)+
            '</tbody></table></div>')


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
        rows=[(r["id"],r["metric"],r["severity"],r["observed"],r["limit"],r["outcome"]) for r in assessment["rules"]]
        summary=f'<p>{priority["passed"]} passed · {priority["failed"]} failed · {priority["unassessed"]} unassessed</p>'
        rules=_table(["Rule","Metric","Severity","Observed","Limit","Outcome"],rows)
        risks=_table(["Rule","Priority","Reason","Next step"],[(r["id"],r["priority"],r["reason"] or r["rationale"],r["next_step"]) for r in priority["issues"]])
    else:
        summary="<p>Current data has not been verified.</p>"
        rules=risks="<p>Verification required; earlier assessments are not shown as current.</p>"
    trail=_table(["Sequence","Stage","Event checksum"],[(e["sequence"],e["stage"],e["hash"]) for e in events])
    pending="<p>A proposed change plan remains pending.</p>" if record["pending_plan"] else "<p>No pending change plan.</p>"
    content=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Xplora readiness report</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2f6f9;color:#18324a;font:15px/1.6 system-ui,sans-serif}}main{{max-width:1050px;margin:auto;padding:28px 18px}}section{{background:white;padding:20px;border:1px solid #dae3eb;border-radius:12px;margin:16px 0}}h1{{font-size:30px}}h2{{font-size:21px}}.status{{font-size:26px;font-weight:700}}.scroll{{overflow:auto;max-width:100%}}table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;border-bottom:1px solid #dae3eb;padding:9px;vertical-align:top;overflow-wrap:anywhere}}th{{background:#edf3f7}}a{{color:#176c82}}:focus-visible{{outline:3px solid #176c82;outline-offset:3px}}p{{overflow-wrap:anywhere}}.mono{{font-family:monospace;overflow-wrap:anywhere}}@media(max-width:520px){{main{{padding:12px}}section{{padding:12px}}}}
</style></head><body><main><header><h1>Xplora readiness report</h1><p>{_text(record["purpose"])}</p><p class="status">{status}</p>{summary}{pending}<nav aria-label="Report sections"><a href="#rules">Rules</a> · <a href="#priorities">Priorities</a> · <a href="#audit">Audit</a></nav></header>
<section id="rules"><h2>Verified policy outcomes</h2>{rules}</section><section id="priorities"><h2>Unresolved priorities</h2>{risks}<p>Priority is based on declared rule severity and evidence state, not a quantitative estimate of harm.</p></section><section id="audit"><h2>Decision history</h2>{trail}<p>Record checksum</p><p class="mono">{_text(record["record_hash"])}</p></section><section><h2>Scope and limitations</h2><p>{_text(record["limitations"])}</p><p>Passing the declared rules does not guarantee fitness for every purpose. This report may contain sensitive metadata.</p></section></main></body></html>"""
    if path is not None:
        with Path(path).open("x",encoding="utf-8") as out:
            out.write(content)
    return content
