import numpy as np
import pandas as pd
import pytest
from scipy.sparse import isspmatrix_csr
from xplora import MixedPreprocessor, Feature, derive_features, save_plan, load_plan


def test_sparse_matches_dense_and_persisted(tmp_path):
    train = pd.DataFrame({"x": [0., 2., np.nan], "category": ["a", "b", None]})
    test = pd.DataFrame({"x": [4., np.nan, 0.], "category": ["unknown", None, "a"]})
    plan = MixedPreprocessor.fit(train, numeric_columns=["x"], categorical_columns=["category"])
    matrix = plan.transform_sparse(test)
    assert isspmatrix_csr(matrix)
    np.testing.assert_allclose(matrix.toarray(), plan.transform(test).to_numpy())
    assert plan.feature_names() == tuple(plan.transform(test).columns)
    path = tmp_path / "plan.json"
    save_plan(plan, path, include_sensitive=True)
    np.testing.assert_allclose(load_plan(path).transform_sparse(test).toarray(), matrix.toarray())
    assert plan.transform_sparse(test.iloc[:0]).shape == (0, matrix.shape[1])


def test_sparse_high_cardinality_and_budget():
    train = pd.DataFrame({"cat": [str(i) for i in range(500)]})
    plan = MixedPreprocessor.fit(train, categorical_columns=["cat"], max_levels=500)
    matrix = plan.transform_sparse(train)
    assert matrix.shape == (500, 502)
    assert matrix.nnz == 500
    with pytest.raises(ValueError, match="budget"):
        plan.transform_sparse(train, max_stored_entries=499)
    strict = MixedPreprocessor.fit(train, categorical_columns=["cat"], max_levels=500, unknown="error")
    with pytest.raises(ValueError, match="Unseen"):
        strict.transform_sparse(pd.DataFrame({"cat": ["unseen"]}))


def test_derive_features_handles_undefined_and_preserves_input():
    frame = pd.DataFrame({"a": [4., -2., 1.], "b": [2., 0., np.inf], "y": [1, 0, 1]}, index=[4, 4, 5])
    original = frame.copy()
    values, audit = derive_features(frame, [Feature("ratio", "ratio", ("a","b")),
                                           Feature("logged", "log1p", ("a",))], target="y")
    assert values.ratio.iloc[0] == 2.
    assert values.ratio.isna().sum() == 2
    assert values.logged.isna().sum() == 1
    assert audit[0]["undefined_or_missing"] == 2
    assert values.index.equals(frame.index)
    pd.testing.assert_frame_equal(frame, original)
    with pytest.raises(ValueError, match="target"):
        derive_features(frame, [Feature("bad", "product", ("a", "y"))], target="y")
    with pytest.raises(ValueError, match="existing"):
        derive_features(frame, [Feature("a", "log1p", ("a",))])
