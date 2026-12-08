"""Explicit data readiness decisions, approved changes and integrity-linked records."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
from ._frame import check_frame, numeric
from .clean import clean
from .compare import compare_datasets
from .contracts import ContractRule,evaluate_contract
from .conditional import ConditionalRule,evaluate_conditional
from .risk import prioritise


def _json(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def _hash(value):
    return sha256(_json(value).encode("utf-8")).hexdigest()


from .fingerprint import dataset_fingerprint as _fingerprint


@dataclass(frozen=True)
class AcceptanceRule:
    id: str
    metric: str
    limit: float
    column: str | None = None
    severity: str = "block"
    rationale: str = ""

    def __post_init__(self):
        if not isinstance(self.id,str) or not self.id.strip():
            raise ValueError("Rule requires an identifier")
        if self.metric not in ("missing_fraction","nonfinite_fraction","duplicate_fraction","minimum_rows","distinct_fraction"):
            raise ValueError("Unknown readiness metric")
        if self.severity not in ("block","review"):
            raise ValueError("Severity must be block or review")
        if isinstance(self.limit,bool) or not isinstance(self.limit,(int,float)) or not math.isfinite(self.limit):
            raise ValueError("Limit must be finite")
        if self.metric=="minimum_rows":
            if self.limit<0 or int(self.limit)!=self.limit or self.column is not None:
                raise ValueError("minimum_rows needs a nonnegative integer and no column")
        elif not 0<=self.limit<=1:
            raise ValueError("Fraction limits must be in [0,1]")
        if self.metric in ("missing_fraction","nonfinite_fraction","distinct_fraction") and (not isinstance(self.column,str) or not self.column.strip()):
            raise ValueError("Column metric requires a column")
        if self.metric=="duplicate_fraction" and self.column is not None:
            raise ValueError("duplicate_fraction is a table metric")
        if not isinstance(self.rationale,str):
            raise TypeError("Rationale must be text")


def assess(frame, rules, *, references=None):
    check_frame(frame)
    rules=tuple(rules)
    if not rules or any(not isinstance(r,(AcceptanceRule,ContractRule,ConditionalRule)) for r in rules):
        raise ValueError("Specify at least one readiness rule")
    if len({r.id for r in rules})!=len(rules):
        raise ValueError("Rule identifiers must be unique")
    rows=len(frame)
    results=[]
    for r in rules:
        if isinstance(r,ConditionalRule):
            results.append(evaluate_conditional(frame,r,references))
            continue
        if isinstance(r,ContractRule):
            results.append(evaluate_contract(frame,r,references))
            continue
        value=None
        if r.metric=="minimum_rows":
            value=rows
        elif r.metric=="duplicate_fraction" and rows and len(frame.columns):
            value=float(frame.duplicated().sum()/rows)
        elif r.column in frame and rows:
            s=frame[r.column]
            if r.metric=="missing_fraction":
                value=float(s.isna().mean())
            elif r.metric=="distinct_fraction":
                value=float(s.nunique(dropna=True)/rows)
            elif r.metric=="nonfinite_fraction" and numeric(s):
                v=s.to_numpy(dtype=float,na_value=np.nan)
                value=float(np.isinf(v).sum()/rows)
        if value is None:
            outcome="unassessed"
        else:
            passed=value>=r.limit if r.metric in ("minimum_rows","distinct_fraction") else value<=r.limit
            outcome="pass" if passed else "fail"
        results.append({"id":r.id,"metric":r.metric,"column":r.column,"limit":r.limit,
                        "severity":r.severity,"rationale":r.rationale,"observed":value,"outcome":outcome})
    status="blocked" if any(r["severity"]=="block" and r["outcome"]!="pass" for r in results) else (
        "review_required" if any(r["outcome"]!="pass" for r in results) else "passed")
    return {"status":status,"rules":results,"rows_checked":rows,
            "scope":"Only the declared rules were assessed. Passing is not universal fitness or approval."}


@dataclass(frozen=True)
class Change:
    id: str
    operation: str
    reason: str
    column: str | None = None
    value: str | int | float | bool | None = None
    addresses: tuple[str,...] = ()
    evidence: tuple[str,...] = ()

    def __post_init__(self):
        if not isinstance(self.id,str) or not self.id.strip() or not isinstance(self.reason,str) or not self.reason.strip():
            raise ValueError("Change requires an identifier and reason")
        if self.operation not in ("fill","strip_text","drop_duplicates","drop_empty_rows"):
            raise ValueError("Unsupported readiness change")
        if self.operation in ("fill","strip_text"):
            if not isinstance(self.column,str) or not self.column.strip():
                raise ValueError("Column required")
        elif self.column is not None:
            raise ValueError("Row operation must not specify a column")
        if self.operation=="fill":
            if type(self.value) not in (str,int,float,bool) or (isinstance(self.value,float) and not math.isfinite(self.value)):
                raise ValueError("Fill requires a finite JSON scalar")
        elif self.value is not None:
            raise ValueError("Only fill accepts a value")
        if not isinstance(self.addresses,tuple) or any(not isinstance(v,str) for v in self.addresses):
            raise ValueError("addresses must be a tuple of rule identifiers")
        if not isinstance(self.evidence,tuple) or any(not isinstance(v,str) for v in self.evidence):
            raise ValueError("evidence must be a tuple of discovery report hashes")


class Readiness:
    """A local, explicit workflow. No operation is approved automatically."""
    def __init__(self,data,*,rules,purpose,target=None,max_row_loss_fraction=0.,references=None, require_preview=False,policy_definition_id=None):
        check_frame(data)
        if not isinstance(purpose,str) or not purpose.strip():
            raise ValueError("Declare the intended data use")
        if target is not None and target not in data:
            raise ValueError("Target column not found")
        if isinstance(max_row_loss_fraction,bool) or not isinstance(max_row_loss_fraction,(int,float)) or not 0<=max_row_loss_fraction<=1:
            raise ValueError("max_row_loss_fraction must be in [0,1]")
        if type(require_preview) is not bool:
            raise ValueError('require_preview must be boolean')
        if policy_definition_id is not None and (not isinstance(policy_definition_id,str) or len(policy_definition_id)!=64 or any(c not in '0123456789abcdef' for c in policy_definition_id)):
            raise ValueError('Invalid policy definition checksum')
        self._policy_definition_id=policy_definition_id
        self._require_preview=require_preview
        self._previewed=set()
        self._max_row_loss_fraction=float(max_row_loss_fraction)
        self._source=data.copy(deep=True)
        self._current=data.copy(deep=True)
        self._rules=tuple(rules)
        self._target=target
        self._purpose=purpose
        self._references={}
        for name,reference in (references or {}).items():
            if not isinstance(name,str) or not name.strip():
                raise ValueError('Reference names must be nonempty strings')
            check_frame(reference)
            self._references[name]=reference.copy(deep=True)
        self._reference_ids={name:_fingerprint(ref) for name,ref in self._references.items()}
        self._source_id=_fingerprint(self._source)
        self._events=[]
        self._changes=()
        self._plan_id=None
        self._discovery_id=None
        self._evidence={}
        self._verified_id=None
        initial=assess(self._source,self._rules,references=self._references)
        self._policy_id=_hash({'purpose':purpose,'target':target,'rules':[asdict(r) for r in self._rules],
                               'max_row_loss_fraction':self._max_row_loss_fraction,'require_preview':require_preview,
                               'references':self._reference_ids,'policy_definition_id':policy_definition_id})
        self._record("initial_assessment",initial)

    def _record(self,stage,details):
        event={"sequence":len(self._events)+1,"stage":stage,"previous":self._events[-1]["hash"] if self._events else None,
               "details":details}
        event["hash"]=_hash(event)
        self._events.append(json.loads(_json(event)))

    @property
    def data(self):
        return self._current.copy(deep=True)

    def discover(self,**options):
        try:
            from xplora_eda import analyse
        except ModuleNotFoundError as exc:
            if exc.name != "xplora_eda":
                raise
            raise ImportError("Discovery requires Xplora-Automated-EDA. See the installation guide for the EDA extra.") from exc
        if "target" in options and options["target"]!=self._target:
            raise ValueError("Cannot override readiness target")
        options["target"]=self._target
        options.setdefault("include_values",False)
        report=analyse(self._current,**options)
        summary=report.to_dict()
        self._discovery_id=_hash(summary)
        self._evidence[self._discovery_id]=_fingerprint(self._current)
        self._record("discover",{"dataset":_fingerprint(self._current),"report_hash":self._discovery_id,
                                 "rows":summary["rows"],"columns":summary["columns"],
                                 "findings":summary["findings"],"investigation_findings":summary.get("investigation_findings"),"settings":summary["settings"]})
        return report

    @property
    def evidence_id(self):
        """Most recent discovery hash for the current dataset, or None."""
        return self._discovery_id if self._evidence.get(self._discovery_id)==_fingerprint(self._current) else None

    def diagnose(self):
        decision=assess(self._current,self._rules,references=self._references)
        self._record("diagnose",decision)
        return json.loads(_json(decision))

    def priorities(self):
        return prioritise(assess(self._current,self._rules,references=self._references))

    def to_interactive_html(self,path=None):
        from .readiness_report import readiness_interactive_html
        return readiness_interactive_html(self.document(),path)

    def to_html(self,path=None):
        from .readiness_report import readiness_html
        return readiness_html(self.document(),path)

    def propose(self,changes):
        changes=tuple(changes)
        if not changes or len(changes)>1000 or any(not isinstance(c,Change) for c in changes):
            raise ValueError("Propose explicit Change objects")
        if len({c.id for c in changes})!=len(changes):
            raise ValueError("Change identifiers must be unique")
        ids={r.id for r in self._rules}
        current_id=_fingerprint(self._current)
        for c in changes:
            if any(self._evidence.get(e)!=current_id for e in c.evidence):
                raise ValueError("Evidence is unknown or belongs to a different dataset version")
            if not set(c.addresses)<=ids:
                raise ValueError("Change references an unknown acceptance rule")
            if c.column is not None and (c.column not in self._current or c.column==self._target):
                raise ValueError("Change references missing or protected target column")
        self._changes=changes
        self._plan_id=_hash(self._plan_body())
        self._previewed.clear()
        self._record("decide",{"plan_id":self._plan_id,"policy_id":self._policy_id,"dataset":current_id,"changes":[_change_record(c,redact=True) for c in changes]})
        return self._plan_id

    def _plan_body(self):
        return {"format":"xplora-change-plan-v1","policy_id":self._policy_id,
                "dataset":_fingerprint(self._current),"references":self._reference_ids,
                "changes":[_change_record(c) for c in self._changes]}

    def export_plan(self,path=None,*,include_sensitive=False):
        """Export the pending proposal, including scalar fill values; not approval."""
        if not self._changes or self._plan_id is None:
            raise ValueError("No pending plan")
        if include_sensitive is not True:
            raise ValueError("Set include_sensitive=True to export full plan")
        result=json.loads(_json(self._plan_body()))
        result["plan_id"]=self._plan_id
        if path is not None:
            with Path(path).open("x",encoding="utf-8") as out:
                json.dump(result,out,ensure_ascii=False,allow_nan=False,indent=2)
                out.write("\n")
        return result

    def restore_plan(self,record):
        """Restore proposal only on matching data/policy/references and known evidence."""
        if not isinstance(record,dict):
            raise ValueError("Plan must be a mapping")
        body=dict(record)
        digest=body.pop("plan_id",None)
        if set(body)!={"format","policy_id","dataset","references","changes"} or body.get("format")!="xplora-change-plan-v1":
            raise ValueError("Unsupported change plan format")
        if not isinstance(digest,str) or _hash(body)!=digest:
            raise ValueError("Plan checksum mismatch")
        expected=self._plan_body()
        if any(body[k]!=expected[k] for k in ("policy_id","dataset","references")):
            raise ValueError("Plan data, policy or reference snapshot does not match")
        raw=body["changes"]
        if not isinstance(raw,list) or not 1<=len(raw)<=1000:
            raise ValueError("Invalid plan change count")
        changes=[]
        for c in raw:
            if not isinstance(c,dict) or set(c)!={"id","operation","reason","column","value","addresses","evidence"}:
                raise ValueError("Invalid plan change fields")
            if not isinstance(c["addresses"],list) or not isinstance(c["evidence"],list):
                raise ValueError("Invalid plan links")
            changes.append(Change(**dict(c,addresses=tuple(c["addresses"]),evidence=tuple(c["evidence"]))))
        return self.propose(changes)

    def discard_plan(self,*,reason):
        if self._plan_id is None:
            raise ValueError("No pending plan")
        if not isinstance(reason,str) or not reason.strip():
            raise ValueError("Record a reason for discarding the plan")
        self._record("discard_plan",{"plan_id":self._plan_id,"reason":reason})
        self._changes=()
        self._plan_id=None
        self._previewed.clear()

    def _candidate(self,plan_id,approved_ids):
        if not isinstance(plan_id,str) or plan_id!=self._plan_id or not self._changes:
            raise ValueError("Approval must reference the current plan")
        approved_ids=tuple(approved_ids)
        if not approved_ids or len(set(approved_ids))!=len(approved_ids) or not set(approved_ids)<={c.id for c in self._changes}:
            raise ValueError("Approve one or more distinct proposed change identifiers")
        # Transactional: if any step fails, leave current data and audit unchanged.
        candidate=self._current.copy(deep=True)
        audit=[]
        before=_fingerprint(candidate)
        for c in self._changes:
            if c.id not in approved_ids:
                continue
            opts={"fill":{c.column:c.value}} if c.operation=="fill" else (
                {"strip_text":(c.column,)} if c.operation=="strip_text" else {c.operation:True})
            result=clean(candidate,**opts)
            candidate=result.data
            audit.append({"id":c.id,"operation":c.operation,"records":result.audit})
        after=_fingerprint(candidate)
        loss=(len(self._source)-len(candidate))/len(self._source) if len(self._source) else 0.
        return candidate,audit,before,after,loss

    def preview(self,*,plan_id,selected_ids):
        """Dry run; no data changes and no approval implied."""
        selected_ids=tuple(selected_ids)
        candidate,audit,before,after,loss=self._candidate(plan_id,selected_ids)
        result={"plan_id":plan_id,"selected_ids":list(selected_ids),"before":before,"after":after,
                "operations":audit,"row_loss_fraction":loss,"row_loss_limit":self._max_row_loss_fraction,
                "within_row_loss_limit":loss<=self._max_row_loss_fraction,
                "policy_before":assess(self._current,self._rules,references=self._references),"policy_after":assess(candidate,self._rules,references=self._references),
                "comparison":compare_datasets(self._current,candidate)}
        self._record("preview",result)
        self._previewed.add((plan_id,frozenset(selected_ids)))
        return json.loads(_json(result))

    def compare_previews(self,*,plan_id,alternatives):
        """Evaluate named subsets independently against the same current data."""
        if not isinstance(alternatives,dict) or not 1<=len(alternatives)<=20:
            raise ValueError("Supply 1–20 named alternatives")
        if any(not isinstance(k,str) or not k.strip() for k in alternatives):
            raise ValueError("Alternative names must be nonempty strings")
        # Compute all candidates before recording anything; no partial audit on failure.
        results=[]
        for name,ids in alternatives.items():
            if isinstance(ids,str):
                raise ValueError("Supply sequences of change identifiers")
            ids=tuple(ids)
            candidate,audit,before,after,loss=self._candidate(plan_id,ids)
            assessment=assess(candidate,self._rules,references=self._references)
            results.append({"name":name,"selected_ids":list(ids),"before":before,"after":after,
                            "row_loss_fraction":loss,"within_row_loss_limit":loss<=self._max_row_loss_fraction,
                            "policy_after":assessment,"comparison":compare_datasets(self._current,candidate),"operations":audit})
        result={"plan_id":plan_id,"alternatives":results,"interpretation":"Independent previews, not approval. No alternative is automatically selected."}
        self._record("compare_previews",result)
        # A comparison is not the exact-subset preview required for approval.
        return json.loads(_json(result))

    def prepare(self,*,plan_id,approved_ids,approved_by,reason):
        if not all(isinstance(x,str) and x.strip() for x in (approved_by,reason)):
            raise ValueError("Record who approved the change and why")
        approved_ids=tuple(approved_ids)
        candidate,audit,before,after,loss=self._candidate(plan_id,approved_ids)
        if self._require_preview and (plan_id,frozenset(approved_ids)) not in self._previewed:
            raise ValueError("Preview this exact subset before approving")
        if loss>self._max_row_loss_fraction:
            raise ValueError("Proposed changes exceed cumulative row loss limit")
        self._record("prepare",{"plan_id":plan_id,"approved_ids":list(approved_ids),"approved_by":approved_by,
                                "reason":reason,"before":before,"after":after,"operations":audit,"cumulative_row_loss_fraction":loss})
        self._current=candidate
        self._changes=()
        self._plan_id=None
        self._previewed.clear()
        self._verified_id=None
        return self.data

    def verify(self):
        before=assess(self._source,self._rules,references=self._references)
        after=assess(self._current,self._rules,references=self._references)
        current_id=_fingerprint(self._current)
        result={"before":before,"after":after,"source_id":self._source_id,"current_id":current_id,
                "rows_removed":len(self._source)-len(self._current),
                "distribution_comparison":compare_datasets(self._source,self._current),
                "removed_columns":[c for c in self._source if c not in self._current],
                "added_columns":[c for c in self._current if c not in self._source],
                "changes_in_missing_fraction":[{"column":c,"before":float(self._source[c].isna().mean()) if len(self._source) else None,
                       "after":float(self._current[c].isna().mean()) if len(self._current) else None} for c in self._source if c in self._current]}
        self._record("verify",result)
        self._verified_id=current_id
        return json.loads(_json(result))

    def document(self,path=None):
        current_id=_fingerprint(self._current)
        record={"format":"xplora-readiness-v2","purpose":self._purpose,"target":self._target,
                "source_id":self._source_id,"current_id":current_id,
                "max_row_loss_fraction":self._max_row_loss_fraction,"reference_ids":self._reference_ids,
                "policy_id":self._policy_id,"policy_definition_id":self._policy_definition_id,"require_preview":self._require_preview,
                "verification_current":self._verified_id==current_id,
                "pending_plan":self._plan_id,
                "status":assess(self._current,self._rules,references=self._references)["status"] if self._verified_id==current_id and self._plan_id is None else "verification_required",
                "events":self._events,
                "limitations":"Local integrity-linked record; not a signed attestation or proof of identity. Fill values omitted from events. Data fingerprints use typed, length-framed SHA-256 and depend on pandas version; supported scalar values only. Reports may contain sensitive metadata."}
        record=json.loads(_json(record))
        record["record_hash"]=_hash(record)
        if path is not None:
            with Path(path).open("x",encoding="utf-8") as out:
                json.dump(record,out,ensure_ascii=False,allow_nan=False,indent=2)
                out.write("\n")
        return record


def _change_record(c,redact=False):
    return {"id":c.id,"operation":c.operation,"reason":c.reason,"column":c.column,
            "value":("omitted" if c.operation=="fill" else None) if redact else c.value,
            "addresses":list(c.addresses),"evidence":list(c.evidence)}


def verify_record(record):
    """Validate hashes and state transitions; not proof of identity or authenticity."""
    try:
        body=dict(record)
        digest=body.pop("record_hash")
        if _hash(body)!=digest or body["format"]!="xplora-readiness-v2":
            return False
        previous=None
        current=body["source_id"]
        pending=None
        allowed=set()
        previews=set()
        evidence={}
        verified=None
        verified_status=None
        events=body["events"]
        if not isinstance(events,list) or not events or events[0]["stage"]!="initial_assessment":
            return False
        for i,entry in enumerate(events,1):
            event=dict(entry)
            h=event.pop("hash")
            if event["sequence"]!=i or event["previous"]!=previous or _hash(event)!=h:
                return False
            previous=h
            stage,d=event["stage"],event["details"]
            if stage=="initial_assessment":
                if i!=1:
                    return False
            elif stage=="discover":
                if d["dataset"]!=current:
                    return False
                evidence[d["report_hash"]]=current
            elif stage=="diagnose":
                pass
            elif stage=="decide":
                if d["dataset"]!=current or d["policy_id"]!=body["policy_id"]:
                    return False
                if any(evidence.get(x)!=current for c in d["changes"] for x in c["evidence"]):
                    return False
                allowed={c["id"] for c in d["changes"]}
                if not allowed or len(allowed)!=len(d["changes"]):
                    return False
                pending=d["plan_id"];previews=set()
            elif stage in ("preview","compare_previews"):
                if pending is None or pending!=d["plan_id"]:
                    return False
                alternatives=[d] if stage=="preview" else d["alternatives"]
                for alt in alternatives:
                    chosen=frozenset(alt["selected_ids"])
                    if not chosen or not chosen<=allowed or len(chosen)!=len(alt["selected_ids"]) or alt["before"]!=current:
                        return False
                    if stage=="preview":
                        previews.add((chosen,alt["after"]))
            elif stage=="discard_plan":
                if pending is None or d["plan_id"]!=pending:
                    return False
                pending=None;previews=set()
            elif stage=="prepare":
                chosen=frozenset(d["approved_ids"])
                if pending is None or d["plan_id"]!=pending or d["before"]!=current or not chosen or not chosen<=allowed or len(chosen)!=len(d["approved_ids"]):
                    return False
                if body["require_preview"] and (chosen,d["after"]) not in previews:
                    return False
                if not 0<=d["cumulative_row_loss_fraction"]<=body["max_row_loss_fraction"]:
                    return False
                if not all(isinstance(d[k],str) and d[k].strip() for k in ("approved_by","reason")):
                    return False
                current=d["after"];pending=None;previews=set();verified=None;verified_status=None
            elif stage=="verify":
                if d["source_id"]!=body["source_id"] or d["current_id"]!=current:
                    return False
                verified=current
                verified_status=d["after"]["status"]
                if verified_status not in ("blocked","review_required","passed"):
                    return False
            else:
                return False
        status=verified_status if verified==current and pending is None else "verification_required"
        return (body["current_id"]==current and body["pending_plan"]==pending
                and body["verification_current"]==(verified==current) and body["status"]==status)
    except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
        return False
