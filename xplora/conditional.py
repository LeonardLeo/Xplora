"""Bounded conditional contracts with explicit unknown-condition handling."""
from dataclasses import dataclass
import math
import operator
import numpy as np
import pandas as pd
from ._frame import check_frame
from .contracts import ContractRule, evaluate_contract, _type_family


@dataclass(frozen=True)
class Condition:
    column: str
    operator: str
    value: str | int | float | bool | None = None

    def __post_init__(self):
        if not isinstance(self.column,str) or not self.column.strip():
            raise ValueError("Condition requires a column name")
        if self.operator not in ("eq","ne","lt","le","gt","ge","missing","present"):
            raise ValueError("Unsupported condition operator")
        if self.operator in ("missing","present"):
            if self.value is not None:
                raise ValueError("Presence conditions take no value")
        elif type(self.value) not in (str,int,float,bool) or (type(self.value) is float and not math.isfinite(self.value)):
            raise ValueError("Condition requires a finite scalar")
        elif self.operator in ("lt","le","gt","ge") and type(self.value) not in (int,float):
            raise ValueError("Ordered conditions require numeric values")


@dataclass(frozen=True)
class ConditionalRule:
    id: str
    conditions: tuple[Condition,...]
    rule: ContractRule
    severity: str = "block"
    rationale: str = ""
    match: str = "all"

    def __post_init__(self):
        if not isinstance(self.id,str) or not self.id.strip() or not isinstance(self.rationale,str):
            raise ValueError("Conditional rule requires id and rationale")
        if not isinstance(self.conditions,tuple) or not 1<=len(self.conditions)<=20 or any(not isinstance(c,Condition) for c in self.conditions):
            raise ValueError("Supply 1–20 conditions")
        if not isinstance(self.rule,ContractRule):
            raise TypeError("Conditional rule requires a ContractRule")
        if self.severity not in ("block","review") or self.match not in ("all","any"):
            raise ValueError("Invalid severity or condition combination")


def evaluate_conditional(frame, rule, references=None):
    """Three-valued conditions; unresolved scope cannot silently pass."""
    check_frame(frame)
    if not isinstance(rule,ConditionalRule):
        raise TypeError("Expected ConditionalRule")
    from dataclasses import asdict
    result={"id":rule.id,"metric":"conditional_contract","severity":rule.severity,
            "rationale":rule.rationale,"conditions":[asdict(c) for c in rule.conditions],
            "match":rule.match,"constraint":asdict(rule.rule),"limit":rule.rule.limit,
            "observed":None,"outcome":"unassessed","rows_checked":len(frame),
            "applicable_rows":0,"excluded_rows":0,"unknown_scope_rows":0}
    states=[]
    for c in rule.conditions:
        if c.column not in frame:
            return dict(result,reason="condition_column_missing")
        s=frame[c.column]
        if c.operator in ("missing","present"):
            states.append(s.isna().to_numpy(dtype=int) if c.operator=="missing" else s.notna().to_numpy(dtype=int))
            continue
        expected="boolean" if type(c.value) is bool else "text" if type(c.value) is str else "numeric"
        if _type_family(s)!=expected:
            return dict(result,reason="condition_type_mismatch")
        fn=getattr(operator,c.operator)
        states.append(np.array([-1 if pd.isna(v) or (expected=="numeric" and not math.isfinite(v)) else int(fn(v,c.value)) for v in s],dtype=np.int8))
    matrix=np.stack(states)
    if rule.match=="all":
        false=(matrix==0).any(axis=0)
        true=(matrix==1).all(axis=0)
    else:
        true=(matrix==1).any(axis=0)
        false=(matrix==0).all(axis=0)
    unknown=~(true|false)
    result.update(applicable_rows=int(true.sum()),excluded_rows=int(false.sum()),unknown_scope_rows=int(unknown.sum()))
    if true.any():
        check=evaluate_contract(frame.iloc[np.flatnonzero(true)],rule.rule,references)
        result.update(check=check,observed=check["observed"])
        if check["outcome"]=="fail":
            return dict(result,outcome="fail",reason="applicable_constraint_failed")
    if unknown.any():
        return dict(result,reason="unknown_condition_scope")
    if not true.any():
        return dict(result,reason="no_applicable_rows")
    return dict(result,outcome=check["outcome"],reason=check.get("reason"))
