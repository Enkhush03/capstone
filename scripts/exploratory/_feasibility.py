# OULAD эхний 28 хоногийн өгөгдлийн боломжийн шинжилгээ (Stage 0 audit)
import pandas as pd, numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, classification_report

D = 'data/raw/'
info = pd.read_csv(D+'studentInfo.csv')
reg = pd.read_csv(D+'studentRegistration.csv')
vle = pd.read_csv(D+'studentVle_daily_aggregated_28days.csv')
sa = pd.read_csv(D+'studentAssessment.csv')
asm = pd.read_csv(D+'assessments.csv')
courses = pd.read_csv(D+'courses.csv')

print('=== STUDENT INFO ===')
print('rows', len(info), 'unique students', info.id_student.nunique())
print(info.final_result.value_counts())
print('missing:\n', info.isna().sum()[info.isna().sum()>0])
print('dups', info.duplicated().sum())
print('\n=== VLE 28d ===')
print('date range', vle.date.min(), vle.date.max(), 'rows', len(vle))
print('unique enrollments with clicks', vle.groupby(['code_module','code_presentation','id_student']).ngroups)
print('click stats', vle.total_clicks.describe().to_dict())
print('\n=== REGISTRATION ===')
print(reg.isna().sum().to_dict())
print('unregistered', reg.date_unregistration.notna().sum())
print('unregistered <=28d', (reg.date_unregistration<=28).sum())
print('\n=== COURSES ===')
print(courses.to_string())
print('\n=== ASSESSMENTS first 28d ===')
asm28 = asm[asm.date<=28]
print('assessments due by d28', len(asm28), 'courses', asm28.groupby(['code_module','code_presentation']).ngroups)
print(asm28.assessment_type.value_counts().to_dict())
sa28 = sa.merge(asm[['id_assessment','code_module','code_presentation','date','weight','assessment_type']], on='id_assessment', how='left')
sa28 = sa28[sa28.date<=28]
print('submissions due<=28d', len(sa28), 'score missing', sa28.score.isna().sum())

# ---- эхний 28 хоногийн feature бүтээх ----
key = ['code_module','code_presentation','id_student']
df = info[key+['final_result','gender','highest_education','age_band','studied_credits','disability','num_of_prev_attempts']].copy()
df['target'] = df.final_result.isin(['Fail','Withdrawn']).astype(int)

# clicks: нийт, идэвхтэй өдөр, сүүлийн 7 хоногийн бууралт, 3 дахь/4 дэх долоо хоног харьцуулалт
g = vle.groupby(key)
agg = g.agg(total_clicks=('total_clicks','sum'), active_days=('date','nunique'), max_date=('date','max'), mean_daily=('total_clicks','mean'), std_daily=('total_clicks','std')).reset_index()
df = df.merge(agg, on=key, how='left')
for c in ['total_clicks','active_days','mean_daily','std_daily']:
    df[c] = df[c].fillna(0)
df['inactive_days'] = 28 - df.active_days
wk = vle.assign(week=(vle.date//7)+1).groupby(key+['week']).total_clicks.sum().unstack(fill_value=0)
wk.columns = [f'week_{c}_clicks' for c in wk.columns]
wk = wk.reset_index()
df = df.merge(wk, on=key, how='left')
for w in range(1,5):
    c=f'week_{w}_clicks'
    if c not in df: df[c]=0
    df[c]=df[c].fillna(0)
df['click_trend_w1_w2'] = df.week_2_clicks - df.week_1_clicks
df['click_trend_w3_w4'] = df.week_4_clicks - df.week_3_clicks
df['week34_vs_week12'] = (df.week_3_clicks+df.week_4_clicks) - (df.week_1_clicks+df.week_2_clicks)
df = df.merge(vle[vle.date>=14].groupby(key).date.nunique().reset_index(name='active_days_last14'), on=key, how='left')
df['active_days_last14']=df.active_days_last14.fillna(0)

# assessment features due by day 28
a = asm[asm.date<=28][['id_assessment','code_module','code_presentation','date','weight']]
subs = sa.merge(a, on='id_assessment', how='inner', suffixes=('','_due'))
sf = subs.groupby(key).agg(n_submitted_28=('id_assessment','nunique'), avg_score_28=('score','mean'), late_days=('date_submitted','mean')).reset_index()
df = df.merge(sf, on=key, how='left')
df['n_submitted_28']=df.n_submitted_28.fillna(0)
df['avg_score_28']=df.avg_score_28.fillna(df.avg_score_28.median())
df['late_days']=df.late_days.fillna(0)
# due-only by course-presentation (needs at least one enrollment)
due = a.groupby(['code_module','code_presentation']).agg(n_due_28=('id_assessment','nunique'), total_weight=('weight','sum')).reset_index()
df = df.merge(due, on=['code_module','code_presentation'], how='left')
df['n_due_28']=df.n_due_28.fillna(0); df['total_weight']=df.total_weight.fillna(0)
df['submit_rate_28'] = np.where(df.n_due_28>0, df.n_submitted_28/df.n_due_28, 0)
df['missed_28'] = df.n_due_28 - df.n_submitted_28

print('\n=== MODEL FEASIBILITY (quick RF, no tuning) ===')
feats = ['total_clicks','active_days','inactive_days','week_1_clicks','week_2_clicks','week_3_clicks','week_4_clicks',
         'click_trend_w1_w2','click_trend_w3_w4','week34_vs_week12','active_days_last14','n_submitted_28','avg_score_28',
         'late_days','submit_rate_28','missed_28','studied_credits','num_of_prev_attempts']
X = df[feats].fillna(0); y = df.target
Xtr,Xte,ytr,yte = train_test_split(X,y,test_size=0.2,stratify=y,random_state=42)
rf = RandomForestClassifier(n_estimators=300,min_samples_leaf=5,n_jobs=-1,random_state=42,class_weight='balanced').fit(Xtr,ytr)
p = rf.predict_proba(Xte)[:,1]
print('positive rate', y.mean().round(4), 'rows', len(df))
print('ROC-AUC', round(roc_auc_score(yte,p),4))
print(classification_report(yte,(p>=0.4).astype(int),digits=3))
print('top features:', sorted(zip(feats,rf.feature_importances_),key=lambda t:-t[1])[:10])
print('\nenrollments per course-presentation:')
print(df.groupby(['code_module','code_presentation']).size().describe())
df.to_csv('data/_feasibility_features.csv', index=False)
