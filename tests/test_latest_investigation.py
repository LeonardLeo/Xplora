import pandas as pd
from xplora import Readiness, AcceptanceRule


def test_new_eda_shape_and_uncertainty_available_through_readiness():
    frame=pd.DataFrame({"x":[1.,None,3.]*20})
    w=Readiness(frame,purpose="quality investigation",rules=[AcceptanceRule("missing","missing_fraction",.1,"x")])
    result=w.discover(shape_columns=("x",),uncertainty_columns=("x",)).to_dict()
    assert result["distribution_shape"]["columns"][0]["finite_sample_rows"]==40
    assert result["missing_uncertainty"]["fields"][0]["missing_rows"]==20
    assert w.diagnose()["status"]=="blocked"
