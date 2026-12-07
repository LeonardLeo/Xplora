"""Versioned, declarative policy definitions; no executable callbacks."""
from dataclasses import dataclass,asdict
from hashlib import sha256
import json
from pathlib import Path
from .readiness import AcceptanceRule,Readiness
from .contracts import ContractRule
from .conditional import ConditionalRule,Condition


def _unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key]=value
    return result


def _digest(body):
    return sha256(json.dumps(body,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()).hexdigest()


def _encode(rule):
    types={AcceptanceRule:"acceptance",ContractRule:"contract",ConditionalRule:"conditional"}
    if type(rule) not in types:
        raise TypeError("Unsupported policy rule")
    return {"type":types[type(rule)],"definition":asdict(rule)}


def _sequence(d,key):
    value=d.get(key,[])
    if not isinstance(value,list):
        raise ValueError('Expected a list for '+key)
    return tuple(value)


def _contract(d):
    if not isinstance(d,dict):
        raise ValueError("Invalid contract definition")
    return ContractRule(**dict(d,columns=_sequence(d,"columns"),reference_columns=_sequence(d,"reference_columns")))


def _decode(obj):
    if not isinstance(obj,dict) or set(obj)!={"type","definition"}:
        raise ValueError("Invalid rule definition")
    d=obj["definition"]
    if not isinstance(d,dict):
        raise ValueError("Invalid rule definition")
    if obj["type"]=="acceptance":
        return AcceptanceRule(**d)
    if obj["type"]=="contract":
        return _contract(d)
    if obj["type"]=="conditional":
        return ConditionalRule(**dict(d,conditions=tuple(Condition(**c) for c in _sequence(d,"conditions")),rule=_contract(d["rule"])))
    raise ValueError("Unknown rule type")


@dataclass(frozen=True)
class Policy:
    name: str
    version: str
    purpose: str
    rules: tuple
    max_row_loss_fraction: float=0.
    require_preview: bool=True

    def __post_init__(self):
        if any(not isinstance(v,str) or not v.strip() for v in (self.name,self.version,self.purpose)):
            raise ValueError("Policy name, version and purpose are required")
        if not isinstance(self.rules,tuple) or not 1<=len(self.rules)<=1000:
            raise ValueError("Policy requires 1–1000 rules in a tuple")
        for r in self.rules:
            _encode(r)
        if len({r.id for r in self.rules})!=len(self.rules):
            raise ValueError("Duplicate policy rule identifier")
        if type(self.max_row_loss_fraction) not in (int,float) or not 0<=self.max_row_loss_fraction<=1 or type(self.require_preview) is not bool:
            raise ValueError("Invalid policy safeguards")

    def to_dict(self):
        body={"format":"xplora-policy-v1","name":self.name,"version":self.version,"purpose":self.purpose,
              "rules":[_encode(r) for r in self.rules],"max_row_loss_fraction":self.max_row_loss_fraction,
              "require_preview":self.require_preview}
        body=json.loads(json.dumps(body,allow_nan=False))
        return dict(body,policy_hash=_digest(body))

    @classmethod
    def from_dict(cls,record):
        if not isinstance(record,dict):
            raise ValueError("Expected policy mapping")
        body=dict(record)
        digest=body.pop("policy_hash",None)
        if set(body)!={"format","name","version","purpose","rules","max_row_loss_fraction","require_preview"} or body["format"]!="xplora-policy-v1" or digest!=_digest(body):
            raise ValueError("Invalid policy format or checksum")
        if not isinstance(body["rules"],list) or not 1<=len(body["rules"])<=1000:
            raise ValueError("Invalid policy rule count")
        try:
            rules=tuple(_decode(r) for r in body["rules"])
            return cls(body["name"],body["version"],body["purpose"],rules,body["max_row_loss_fraction"],body["require_preview"])
        except (KeyError,TypeError) as exc:
            raise ValueError("Malformed policy") from exc

    def start(self,data,*,target=None,references=None):
        return Readiness(data,rules=self.rules,purpose=self.purpose,target=target,references=references,
                         max_row_loss_fraction=self.max_row_loss_fraction,require_preview=self.require_preview,
                         policy_definition_id=self.to_dict()["policy_hash"])

    def save(self,path):
        with Path(path).open("x",encoding="utf-8") as stream:
            json.dump(self.to_dict(),stream,ensure_ascii=False,allow_nan=False,indent=2)

    @classmethod
    def load(cls,path):
        with Path(path).open("rb") as stream:
            data=stream.read(4_000_001)
        if len(data)>4_000_000:
            raise ValueError("Policy file exceeds size budget")
        return cls.from_dict(json.loads(data,object_pairs_hook=_unique_object))
