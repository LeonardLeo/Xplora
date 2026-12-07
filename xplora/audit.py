"""Independently reassess supplied snapshots against a verified local record."""
from .readiness import verify_record,assess
from .fingerprint import dataset_fingerprint
from .policy import Policy


def verify_snapshots(record,source,current,*,policy,references=None):
    if not isinstance(policy,Policy):
        raise TypeError("Expected a versioned Policy")
    if not verify_record(record):
        return {"verified":False,"reason":"inconsistent_record"}
    if not record["verification_current"] or record["pending_plan"] is not None:
        return {"verified":False,"reason":"verification_required"}
    session=policy.start(source,target=record["target"],references=references)
    initial=session.document()
    if any(initial[k]!=record[k] for k in ("source_id","policy_id","policy_definition_id","reference_ids")):
        return {"verified":False,"reason":"source_policy_or_references_mismatch"}
    if dataset_fingerprint(current)!=record["current_id"]:
        return {"verified":False,"reason":"current_snapshot_mismatch"}
    last=next(e["details"] for e in reversed(record["events"]) if e["stage"]=="verify")
    before=assess(source,policy.rules,references=references)
    after=assess(current,policy.rules,references=references)
    # Assessments use JSON-compatible scalar structures; normalize tuples.
    import json
    def canonical(v):
        return json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    if canonical(before)!=canonical(last["before"]) or canonical(after)!=canonical(last["after"]):
        return {"verified":False,"reason":"assessment_mismatch"}
    return {"verified":True,"status":after["status"],"reason":None,
            "interpretation":"Supplied snapshots and recomputed policy outcomes match the consistent record. Does not replay every transformation or authenticate approvals."}
