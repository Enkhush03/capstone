import pandas as pd, numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, classification_report
df=pd.read_csv('data/_feasibility_features.csv')
reg=pd.read_csv('data/raw/studentRegistration.csv')
key=['code_module','code_presentation','id_student']
df=df.merge(reg[key+['date_unregistration']],on=key,how='left')
feats=['total_clicks','active_days','inactive_days','week_1_clicks','week_2_clicks','week_3_clicks','week_4_clicks','click_trend_w1_w2','click_trend_w3_w4','week34_vs_week12','active_days_last14','n_submitted_28','avg_score_28','late_days','submit_rate_28','missed_28','studied_credits','num_of_prev_attempts']
for label,sub in [('ALL',df),('EXCLUDE unreg<=28',df[~(df.date_unregistration<=28)])]:
    X=sub[feats].fillna(0); y=sub.target
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,stratify=y,random_state=42)
    m=RandomForestClassifier(n_estimators=300,min_samples_leaf=5,n_jobs=-1,random_state=42,class_weight='balanced').fit(Xtr,ytr)
    p=m.predict_proba(Xte)[:,1]
    print(label,'n=',len(sub),'pos=',round(y.mean(),3),'AUC=',round(roc_auc_score(yte,p),4))
    print(classification_report(yte,(p>=0.5).astype(int),digits=3,zero_division=0))
print(df.groupby('code_module').target.agg(['mean','size']).round(3).to_string())
