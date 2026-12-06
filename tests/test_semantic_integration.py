import pandas as pd
from xplora import Xplora


def test_semantic_integration():
    frame = pd.DataFrame({"code": ["001", "002", "003"], "amount": [2., 4., 8.]})
    result = Xplora(frame).eda().to_dict()
    assert result["fields"]["code"]["semantic"]["suggestion"] == "possible_identifier"
    assert result["fields"]["amount"]["semantic"]["suggestion"] == "numeric"
