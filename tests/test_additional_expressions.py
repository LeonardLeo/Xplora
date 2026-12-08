import numpy as np
import pandas as pd
from xplora import Feature, derive_features

def test_additional_expressions():
    frame=pd.DataFrame({"x":[4.,-9.,1e308,np.nan],"y":[2.,3.,1e308,1.]})
    before=frame.copy()
    out,audit=derive_features(frame,[Feature("total","sum",("x","y")),Feature("magnitude","absolute",("x",)),Feature("root","sqrt",("x",)),Feature("squared","square",("x",))])
    assert out.total.iloc[0]==6
    assert out.magnitude.iloc[1]==9
    assert out.root.iloc[0]==2 and np.isnan(out.root.iloc[1])
    assert out.squared.iloc[1]==81 and np.isnan(out.squared.iloc[2])
    assert audit[0]["undefined_or_missing"]==2
    pd.testing.assert_frame_equal(frame,before)
