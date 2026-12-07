"""Key-based reconciliation, independent of row order or index labels."""
import math
import pandas as pd
from ._frame import check_frame
from .contracts import _columns,_type_family


def reconcile(reference,current,*,keys,fields,max_rows=500000):
    """Compare exact complete unique keys and matched values without returning raw rows."""
    check_frame(reference);check_frame(current)
    _columns(keys);_columns(fields)
    if set(keys)&set(fields):
        raise ValueError("Keys and comparison fields must be distinct")
    if type(max_rows) is not int or max_rows<1 or max(len(reference),len(current))>max_rows:
        raise ValueError("Reconciliation row budget exceeded")
    for f in (reference,current):
        if any(c not in f for c in keys+fields):
            raise ValueError("Missing reconciliation field")
        if f[list(keys)].isna().any().any() or f[list(keys)].duplicated().any():
            raise ValueError("Reconciliation requires complete unique keys")
    families={}
    for c in keys+fields:
        a,b=reference[c],current[c]
        family=_type_family(a)
        if family is None or family!=_type_family(b) or (family=="datetime" and a.dtype!=b.dtype):
            raise ValueError(f"Incompatible reconciliation types: {c}")
        families[c]=family
        if family=="numeric" and c in keys and any(not math.isfinite(x) for s in (a,b) for x in s):
            raise ValueError("Nonfinite reconciliation key")
    def rows(frame):
        return {tuple(row[:len(keys)]):tuple(row[len(keys):]) for row in frame[list(keys+fields)].itertuples(index=False,name=None)}
    a,b=rows(reference),rows(current)
    matched=a.keys()&b.keys()
    results=[{"column":c,"equal":0,"changed":0,"both_missing":0,"became_missing":0,"became_present":0,"nonfinite":0} for c in fields]
    changed_rows=0
    unassessed_rows=0
    for key in matched:
        changed=False
        unresolved=False
        for r,x,y in zip(results,a[key],b[key]):
            mx,my=bool(pd.isna(x)),bool(pd.isna(y))
            if mx and my:
                r["both_missing"]+=1
            elif my:
                r["became_missing"]+=1;changed=True
            elif mx:
                r["became_present"]+=1;changed=True
            elif families[r["column"]]=="numeric" and (not math.isfinite(x) or not math.isfinite(y)):
                r["nonfinite"]+=1;unresolved=True
            elif x==y:
                r["equal"]+=1
            else:
                r["changed"]+=1;changed=True
        changed_rows+=int(changed)
        unassessed_rows+=int(unresolved)
    return {"reference_rows":len(a),"current_rows":len(b),"matched_rows":len(matched),
            "removed_keys":len(a.keys()-b.keys()),"added_keys":len(b.keys()-a.keys()),
            "changed_matched_rows":changed_rows,"unassessed_matched_rows":unassessed_rows,
            "keys":list(keys),"fields":results,
            "interpretation":"Exact key and value comparisons; missing-to-missing is separate from equality. Nonfinite numeric comparisons are unassessed. No raw keys or values exported."}
