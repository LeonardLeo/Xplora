"""Explainable policy prioritisation, not an estimated probability of harm."""
from collections import Counter


def prioritise(assessment):
    """Order unresolved rules by severity and evidential state.

    Do not compare numeric deviations between unrelated metrics or assign
    unvalidated probability/risk scores.
    """
    rules=assessment["rules"]
    counts=Counter(r["outcome"] for r in rules)
    issues=[]
    for r in rules:
        if r["outcome"]=="pass":
            continue
        priority=("blocking_failure" if r["severity"]=="block" and r["outcome"]=="fail"
                  else "blocking_unknown" if r["severity"]=="block"
                  else "review_failure" if r["outcome"]=="fail" else "review_unknown")
        issues.append({"id":r["id"],"metric":r["metric"],"priority":priority,
                       "outcome":r["outcome"],"severity":r["severity"],
                       "observed":r.get("observed"),"limit":r.get("limit"),
                       "reason":r.get("reason"),"rationale":r.get("rationale",""),
                       "next_step":"Resolve or investigate the declared violation" if r["outcome"]=="fail"
                                   else "Obtain sufficient compatible evidence to assess the rule"})
    order={"blocking_failure":0,"blocking_unknown":1,"review_failure":2,"review_unknown":3}
    issues.sort(key=lambda x:order[x["priority"]])
    return {"status":assessment["status"],"rules_total":len(rules),"passed":counts["pass"],
            "failed":counts["fail"],"unassessed":counts["unassessed"],"issues":issues,
            "interpretation":"Priority reflects declared policy severity and evidence state only; no probability, financial risk or universal data-quality score is inferred."}
