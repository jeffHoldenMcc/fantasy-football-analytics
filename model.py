"""Train only on 2025 running backs. One example per eligible game endpoint."""
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss

FEATURES = ['ppr','change_ppr','carries','change_carries','targets','change_targets','sd']
def examples(data):
    rb=data[data.position=='RB'].copy()
    g=rb.groupby('player_id')
    x=pd.DataFrame(index=rb.index)
    for f in ['ppr','carries','targets']:
        x[f]=g[f].transform(lambda r:r.expanding().mean())
        x['change_'+f]=g[f].transform(lambda r:r.rolling(3).mean())-x[f]
    x['sd']=g.ppr.transform(lambda r:r.expanding().std())
    future=sum(g.ppr.shift(-k) for k in [1,2,3])/3
    x['hit']=(future-x.ppr>=3-1e-9).astype(int)
    return x.loc[(g.cumcount()>=5)&future.notna()]

def fit(prior,current):
    a,b=examples(prior),examples(current)
    model=make_pipeline(StandardScaler(),LogisticRegression()).fit(a[FEATURES],a.hit)
    p=model.predict_proba(b[FEATURES])[:,1]
    return model,dict(train=len(a),test=len(b),hits=int(b.hit.sum()),rate=a.hit.mean(),
                 auc=roc_auc_score(b.hit,p),brier=brier_score_loss(b.hit,p),
                 baseline=brier_score_loss(b.hit,[a.hit.mean()]*len(b)))
