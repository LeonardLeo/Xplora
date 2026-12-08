"""Declarative table constraints; no eval, callbacks or implicit casts."""
from dataclasses import dataclass
import math
import operator
import numpy as np
import pandas as pd
from ._frame import check_frame,numeric


def _columns(value):
    if not isinstance(value,tuple) or not value or any(not isinstance(x,str) or not x.strip() for x in value) or len(set(value))!=len(value):
        raise ValueError("Specify a nonempty tuple of distinct column names")


@dataclass(frozen=True)
class ContractRule:
    id: str
    kind: str
    columns: tuple[str,...]
    limit: float=0.
    severity: str="block"
    rationale: str=""
    operator: str | None=None
    reference: str | None=None
    reference_columns: tuple[str,...]=()
    nulls: str="fail"

    def __post_init__(self):
        _columns(self.columns)
        if not isinstance(self.id,str) or not self.id.strip() or not isinstance(self.rationale,str):
            raise ValueError("Contract rule requires an identifier and text rationale")
        if self.kind not in ("required","unique_key","compare","foreign_key","sum_equals"):
            raise ValueError("Unknown contract kind")
        if self.severity not in ("block","review") or self.nulls not in ("fail","ignore"):
            raise ValueError("Invalid severity or null policy")
        if type(self.limit) not in (int,float) or not math.isfinite(self.limit) or not 0<=self.limit<=1:
            raise ValueError("Violation fraction limit must be in [0,1]")
        if self.kind=="required" and self.nulls!="fail":
            raise ValueError("Required columns cannot ignore missing values")
        if self.kind=="sum_equals" and not 3<=len(self.columns)<=20:
            raise ValueError("Sum identity requires result and 2–19 operand columns")
        if self.kind=="compare":
            if len(self.columns)!=2 or self.operator not in ("le","lt","ge","gt","eq","ne"):
                raise ValueError("Comparison requires two columns and a supported operator")
        elif self.operator is not None:
            raise ValueError("Operator only applies to comparisons")
        if self.kind=="foreign_key":
            _columns(self.reference_columns)
            if not isinstance(self.reference,str) or not self.reference.strip() or len(self.columns)!=len(self.reference_columns):
                raise ValueError("Foreign key requires a named reference and matching key arity")
        elif self.reference is not None or self.reference_columns:
            raise ValueError("Reference only applies to foreign keys")


def _type_family(s):
    if pd.api.types.is_bool_dtype(s):
        return "boolean"
    if numeric(s):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    if s.dropna().map(lambda x:isinstance(x,str)).all():
        return "text"
    return None


def _missing(frame,columns):
    return frame[list(columns)].isna().any(axis=1).to_numpy()


def _key_rows(frame,columns,mask):
    # Exact Python integers retained; no casting to floating point.
    return list(frame.loc[mask,list(columns)].itertuples(index=False,name=None))


def evaluate_contract(frame,rule,references=None):
    """Evaluate violation fractions over all rows, excluding nulls only if requested."""
    check_frame(frame)
    if not isinstance(rule,ContractRule):
        raise TypeError("Expected ContractRule")
    result={"id":rule.id,"metric":rule.kind,"columns":list(rule.columns),"column":None,
            "limit":rule.limit,"severity":rule.severity,"rationale":rule.rationale,
            "nulls":rule.nulls,"operator":rule.operator,"reference":rule.reference,
            "reference_columns":list(rule.reference_columns),"rows_checked":len(frame),
            "observed":None,"outcome":"unassessed","violations":None,"eligible_rows":0}
    def unavailable(reason):
        return dict(result,reason=reason)
    if any(c not in frame for c in rule.columns):
        return unavailable("missing_columns")
    missing=_missing(frame,rule.columns)
    present=~missing
    eligible=len(frame) if rule.nulls=="fail" else int(present.sum())
    violations=int(missing.sum()) if rule.nulls=="fail" else 0
    result["missing_rows"]=int(missing.sum())
    if rule.kind=="required":
        pass
    elif rule.kind=="unique_key":
        # Every row sharing a complete duplicated key is a violation.
        keys=frame.loc[present,list(rule.columns)]
        violations+=int(keys.duplicated(keep=False).sum())
    elif rule.kind=="sum_equals":
        if any(not numeric(frame[c]) for c in rule.columns):
            return unavailable("sum_identity_requires_numeric_columns")
        for row in _key_rows(frame,rule.columns,present):
            # Convert numpy integers to unbounded Python integers before summing.
            values=[int(v) if isinstance(v,(int,np.integer)) else float(v) for v in row]
            if any(not math.isfinite(v) for v in values) or sum(values[1:])!=values[0]:
                violations+=1
    elif rule.kind=="compare":
        a,b=(frame[c] for c in rule.columns)
        fa,fb=_type_family(a),_type_family(b)
        if fa is None or fa!=fb:
            return unavailable("incompatible_column_types")
        if fa=="datetime" and a.dtype!=b.dtype:
            return unavailable("incompatible_datetime_types")
        if rule.operator not in ("eq","ne") and fa not in ("numeric","datetime"):
            return unavailable("ordered_comparison_requires_numeric_or_datetime")
        if fa=="numeric":
            finite=np.isfinite(a.to_numpy(dtype=float,na_value=np.nan)) & np.isfinite(b.to_numpy(dtype=float,na_value=np.nan))
            violations+=int((present & ~finite).sum())
            present &= finite
        func=getattr(operator,rule.operator)
        # Compare Python scalars rather than aligned pandas indexes or coerced floats.
        violations+=sum(not bool(func(x,y)) for x,y in _key_rows(frame,rule.columns,present))
    else:
        reference=(references or {}).get(rule.reference)
        if reference is None:
            return unavailable("reference_unavailable")
        check_frame(reference)
        if any(c not in reference for c in rule.reference_columns):
            return unavailable("missing_reference_columns")
        for left,right in zip(rule.columns,rule.reference_columns):
            a,b=frame[left],reference[right]
            fa,fb=_type_family(a),_type_family(b)
            if fa is None or fa!=fb or (fa=="datetime" and a.dtype!=b.dtype):
                return unavailable("incompatible_key_types")
            # Infinite keys are not meaningful reference identifiers.
            if fa=="numeric" and (np.isinf(a.to_numpy(dtype=float,na_value=np.nan)).any() or np.isinf(b.to_numpy(dtype=float,na_value=np.nan)).any()):
                return unavailable("nonfinite_key")
        if _missing(reference,rule.reference_columns).any() or reference[list(rule.reference_columns)].duplicated().any():
            return unavailable("reference_key_not_complete_and_unique")
        keys=set(_key_rows(reference,rule.reference_columns,np.ones(len(reference),dtype=bool)))
        violations+=sum(key not in keys for key in _key_rows(frame,rule.columns,present))
        result["reference_rows"]=len(reference)
    if eligible==0:
        return unavailable("no_eligible_rows")
    fraction=violations/eligible
    return dict(result,observed=fraction,outcome="pass" if fraction<=rule.limit else "fail",
                violations=violations,eligible_rows=eligible)
