"""Type-aware, length-framed SHA-256 dataset fingerprints.

This format covers supported scalar values, row/index order and schema metadata.
It is a version-scoped local integrity check, not a signature or anonymisation.
"""
from datetime import date,datetime,timedelta
from decimal import Decimal
from hashlib import sha256
import json
import math
import numpy as np
import pandas as pd
from ._frame import check_frame


def _scalar(v):
    if v is None or v is pd.NA or v is pd.NaT:
        return ["missing"]
    if isinstance(v,(bool,np.bool_)):
        return ["bool",bool(v)]
    if isinstance(v,(int,np.integer)) and not isinstance(v,np.timedelta64):
        return ["int",str(int(v))]
    if isinstance(v,(float,np.floating)):
        if isinstance(v,np.floating) and v.dtype.itemsize>8:
            raise ValueError("Extended precision floats are unsupported in readiness fingerprints")
        x=float(v)
        return ["missing"] if math.isnan(x) else ["float",x.hex()]
    if isinstance(v,str):
        return ["text",v]
    if isinstance(v,bytes):
        return ["bytes",v.hex()]
    if isinstance(v,(pd.Timestamp,datetime,np.datetime64)):
        x=pd.Timestamp(v)
        return ["missing"] if pd.isna(x) else ["datetime",x.isoformat(),str(x.tz)]
    if isinstance(v,(pd.Timedelta,timedelta,np.timedelta64)):
        x=pd.Timedelta(v)
        return ["missing"] if pd.isna(x) else ["duration",x.isoformat()]
    if isinstance(v,date):
        return ["date",v.isoformat()]
    if isinstance(v,Decimal):
        return ["decimal",str(v)]
    if isinstance(v,tuple):
        return ["tuple",[_scalar(x) for x in v]]
    raise ValueError(f"Unsupported readiness fingerprint scalar: {type(v).__name__}")


def _dtype(dtype):
    result={"dtype":str(dtype)}
    if isinstance(dtype,pd.CategoricalDtype):
        result.update(ordered=dtype.ordered,categories=[_scalar(x) for x in dtype.categories],
                      category_dtype=str(dtype.categories.dtype))
    return result


def dataset_fingerprint(frame):
    check_frame(frame)
    h=sha256()
    def write(value):
        raw=json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
        h.update(len(raw).to_bytes(8,"big"))
        h.update(raw)
    index=frame.index
    write({"format":"xplora-dataset-v2","pandas":pd.__version__,"shape":list(frame.shape),
           "columns":list(frame),"column_index_names":[_scalar(v) for v in frame.columns.names],
           "dtypes":[_dtype(d) for d in frame.dtypes],"index_type":type(index).__name__,
           "index_names":[_scalar(v) for v in index.names],
           "index_dtypes":[_dtype(level.dtype) for level in index.levels] if isinstance(index,pd.MultiIndex) else [_dtype(index.dtype)]})
    for key in index:
        write(_scalar(key))
    for _,series in frame.items():
        for value in series:
            write(_scalar(value))
    return h.hexdigest()
