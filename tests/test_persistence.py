import json
import pandas as pd
import pytest
from xplora import NumericPreprocessor, MixedPreprocessor, save_plan, load_plan


@pytest.mark.parametrize("mixed", [False, True])
def test_roundtrip(tmp_path, mixed):
    data = pd.DataFrame({"x": [1., 3., None], "group": ["private-a", "private-b", None], "y": [0, 1, 0]})
    plan = (MixedPreprocessor.fit(data, numeric_columns=["x"], categorical_columns=["group"], target="y", scale=True)
            if mixed else NumericPreprocessor.fit(data, columns=["x"], target="y", scale=True))
    path = tmp_path / "plan.json"
    with pytest.raises(ValueError, match="include_sensitive"):
        save_plan(plan, path)
    save_plan(plan, path, include_sensitive=True)
    restored = load_plan(path)
    pd.testing.assert_frame_equal(plan.transform(data), restored.transform(data))
    assert plan == restored
    with pytest.raises(FileExistsError):
        save_plan(plan, path, include_sensitive=True)


@pytest.mark.parametrize("change", ["version", "scale", "target", "extra", "nan", "duplicate"])
def test_reject_malformed_plans(tmp_path, change):
    data = pd.DataFrame({"x": [1., 3.]})
    path = tmp_path / "plan.json"
    save_plan(NumericPreprocessor.fit(data, columns=["x"]), path, include_sensitive=True)
    obj = json.loads(path.read_text())
    if change == "version":
        obj["version"] = True
    elif change == "scale":
        obj["plan"]["features"][0]["scale"] = 0
    elif change == "target":
        obj["plan"]["excluded_target"] = "x"
    elif change == "extra":
        obj["extra"] = "unexpected"
    elif change == "nan":
        obj["plan"]["features"][0]["fill"] = float("nan")
    else:
        obj["plan"]["features"].append(obj["plan"]["features"][0])
    path.write_text(json.dumps(obj))
    with pytest.raises(ValueError):
        load_plan(path)


def test_reject_duplicate_json_fields(tmp_path):
    p = tmp_path / "duplicate.json"
    p.write_text('{"format":"x","format":"y"}')
    with pytest.raises(ValueError, match="Duplicate"):
        load_plan(p)


def test_reject_mixed_target_mismatch(tmp_path):
    plan = MixedPreprocessor.fit(pd.DataFrame({"a":[1., 2.], "b":["x", "y"]}),
                                 numeric_columns=["a"], categorical_columns=["b"], target="y")
    p = tmp_path / "plan.json"
    save_plan(plan, p, include_sensitive=True)
    obj = json.loads(p.read_text())
    obj["plan"]["numeric"]["excluded_target"] = "different"
    p.write_text(json.dumps(obj))
    with pytest.raises(ValueError, match="Inconsistent"):
        load_plan(p)
