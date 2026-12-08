"""Exercise actual bundled scikit-learn datasets without redistributing records."""
import json
import numpy as np
import pandas as pd
from sklearn.datasets import load_wine, load_diabetes
from sklearn.model_selection import train_test_split
from sklearn.linear_model import Ridge
from xplora import PCATransformer, NumericPreprocessor, regression_diagnostics, DistanceDetector, calibrate_detector, evaluate_detector

def main():
    wine=load_wine(as_frame=True).frame
    cols=["alcohol","malic_acid","ash","color_intensity"]
    train, held=train_test_split(wine,test_size=.4,random_state=42,stratify=wine.target)
    pca=PCATransformer.fit(train,columns=cols,components=3,target="target")
    scores=pca.transform(held)
    assert scores.shape==(len(held),3) and np.isfinite(scores.to_numpy()).all()
    # Actual wine observations: treat one cultivar as reference and the remaining
    # cultivars as distribution-shift examples, not ground-truth corrupt records.
    reference=wine[wine.target==0]
    fit,rest=train_test_split(reference,test_size=.5,random_state=42)
    validation,test=train_test_split(rest,test_size=.4,random_state=42)
    detector=DistanceDetector.fit(fit,columns=cols)
    calibrated,audit=calibrate_detector(detector,validation,alpha=.1)
    evaluation=pd.concat([test,wine[wine.target!=0]])
    metrics=evaluate_detector(calibrated,evaluation,(evaluation.target!=0).astype(int))
    diabetes=load_diabetes(as_frame=True).frame
    a,b=train_test_split(diabetes,test_size=.25,random_state=42)
    features=[c for c in a if c!="target"]
    plan=NumericPreprocessor.fit(a,columns=features,target="target",scale=True)
    model=Ridge().fit(plan.transform(a),a.target)
    result=regression_diagnostics(b.target,model.predict(plan.transform(b)),baseline=np.repeat(a.target.mean(),len(b)))
    print(json.dumps({"wine":{"rows":len(wine),"pca_heldout_rows":len(held),"calibration":audit,"cultivar_shift":metrics},"diabetes":{"rows":len(diabetes),"regression":result}},allow_nan=False))
if __name__=="__main__":
    main()
