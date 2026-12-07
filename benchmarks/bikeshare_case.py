"""Public-data readiness case: hourly and daily Capital Bikeshare counts.

Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5W894 — CC BY 4.0.
Download from UCI; no raw source data is committed.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
import pandas as pd
from xplora import Policy,AcceptanceRule,ContractRule,ConditionalRule,Condition,reconcile,verify_snapshots


URL="https://archive.ics.uci.edu/static/public/275/bike%2Bsharing%2Bdataset.zip"


def main():
    with urlopen(URL,timeout=60) as response:
        payload=response.read(5_000_001)
    if len(payload)>5_000_000:
        raise ValueError("Archive exceeds download budget")
    with ZipFile(BytesIO(payload)) as archive:
        def load(name):
            matches=[x for x in archive.infolist() if x.filename.rsplit("/",1)[-1]==name]
            if len(matches)!=1 or matches[0].file_size>5_000_000:
                raise ValueError("Unexpected archive contents")
            return pd.read_csv(BytesIO(archive.read(matches[0])))
        hourly,daily=load("hour.csv"),load("day.csv")
    source_digest=sha256(payload).hexdigest()
    required=["dteday","hr","cnt","casual","registered","instant","workingday","holiday","temp","hum"]
    assert all(c in hourly for c in required)
    assert len(hourly)>10000 and len(daily)>700
    frame=hourly.copy()
    frame["timestamp"]=pd.to_datetime(frame.dteday,format="%Y-%m-%d",errors="raise")+pd.to_timedelta(frame.hr,unit="h")
    expected=pd.DataFrame({"timestamp":pd.date_range("2011-01-01","2012-12-31 23:00",freq="h")})
    policy=Policy("hourly-demand","1.0","Complete hourly forecasting grid and count reconciliation",
                  (ContractRule("timestamp","unique_key",("timestamp",)),
                   ContractRule("grid-membership","foreign_key",("timestamp",),reference="grid",reference_columns=("timestamp",)),
                   AcceptanceRule("coverage","minimum_rows",len(expected)),
                   ContractRule("counts-present","required",("cnt","casual","registered")),
                   ContractRule("count-identity","sum_equals",("cnt","casual","registered"))))
    w=policy.start(frame,target="cnt",references={"grid":expected})
    report=w.discover(task="forecasting",time_column="timestamp",frequency="1h",max_lags=1,seasonal_lags=(24,168),
                      max_correlation_columns=5,shape_columns=("cnt",),identifier_columns=("instant","casual","registered"),
                      stratified_pairs=(("temp","cnt"),),stratified_group="workingday",subgroup_column="workingday",subgroup_fields=("cnt",))
    r=report.to_dict()
    assessment=w.verify()
    record=w.document()
    independent=verify_snapshots(record,frame,w.data,policy=policy,references={"grid":expected})
    assert independent["verified"]
    assert w.data.equals(frame)
    expected_hours=len(expected)
    missing_hours=len(set(expected.timestamp)-set(frame.timestamp))
    # Reconcile daily totals against the separate supplied daily file.
    aggregated=hourly.groupby("dteday",as_index=False)[["cnt","casual","registered"]].sum()
    daily_check=reconcile(daily,aggregated,keys=("dteday",),fields=("cnt","casual","registered"))
    assert daily_check["matched_rows"]==len(daily)
    assert r["temporal"]["distinct_timestamps"]==frame.timestamp.nunique()
    assert assessment["after"]["status"]==("blocked" if missing_hours else "passed")
    output=Path("results/bikeshare");output.mkdir(parents=True,exist_ok=True)
    summary={"source":URL,"archive_sha256":source_digest,"licence":"CC BY 4.0","hourly_rows":len(frame),"daily_rows":len(daily),
             "expected_hours":expected_hours,"missing_hours":missing_hours,
             "readiness_status":record["status"],"rules":assessment["after"]["rules"],
             "independent_snapshot_verification":independent,"daily_reconciliation":daily_check,
             "temporal_gap_intervals":r["temporal"]["intervals_longer_than_frequency"],
             "stratified_relationship":r["stratified_relationships"][0],
             "note":"The complete-grid policy is an illustrative forecasting requirement, not an assertion that the publisher promised uninterrupted hourly coverage. No missing hours are invented."}
    (output/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    w.document(output/"readiness.json");w.to_html(output/"readiness.html");report.to_html(output/"eda.html")
    print(json.dumps(summary,allow_nan=False))


if __name__=="__main__":
    main()
