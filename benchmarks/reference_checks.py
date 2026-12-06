"""Compare fitted PCA, preprocessing and regression against scikit-learn."""
import numpy as np
import pandas as pd
from sklearn.datasets import load_wine,load_diabetes
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from sklearn.model_selection import train_test_split
from xplora import PCATransformer, NumericPreprocessor, regression_diagnostics
def main():
    wine=load_wine(as_frame=True).frame.drop(columns="target")
    train,test=train_test_split(wine,test_size=.3,random_state=42)
    pca=PCATransformer.fit(train,columns=list(train),components=3)
    a,b=train.to_numpy(),test.to_numpy()
    centre,scale=a.mean(axis=0),a.std(axis=0,ddof=1)
    ref=PCA(n_components=3,svd_solver="full").fit((a-centre)/scale)
    np.testing.assert_allclose(pca.explained_variance_fraction,ref.explained_variance_ratio_,rtol=1e-8)
    # Compare projections after resolving arbitrary component signs.
    expected=ref.transform((b-centre)/scale)
    signs=np.sign(np.sum(np.asarray(pca.directions)*ref.components_,axis=1))
    np.testing.assert_allclose(pca.transform(test).to_numpy(),expected*signs,rtol=1e-8,atol=1e-9)
    train=train.copy();test=test.copy()
    train.iloc[::9,0]=np.nan;test.iloc[::5,0]=np.nan
    plan=NumericPreprocessor.fit(train,columns=list(train),scale=True)
    imputer=SimpleImputer(strategy="median").fit(train)
    scaler=StandardScaler().fit(imputer.transform(train))
    np.testing.assert_allclose(plan.transform(test).to_numpy(),scaler.transform(imputer.transform(test)),rtol=1e-8,atol=1e-9)
    y=load_diabetes().target
    predicted=y*.8+15
    metrics=regression_diagnostics(y,predicted)
    np.testing.assert_allclose([metrics["mae"],metrics["rmse"],metrics["r2"]],[mean_absolute_error(y,predicted),np.sqrt(mean_squared_error(y,predicted)),r2_score(y,predicted)],rtol=1e-10)
    print("Reference checks passed: fitted PCA, numeric preprocessing and regression metrics")
if __name__=="__main__":
    main()
