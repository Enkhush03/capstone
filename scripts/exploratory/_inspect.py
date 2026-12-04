import csv
for f in ['studentInfo.csv','studentVle_daily_aggregated_28days.csv','studentAssessment.csv','assessments.csv','courses.csv','studentRegistration.csv','vle.csv']:
    p='data/raw/'+f
    with open(p, encoding='utf-8-sig', newline='') as fh:
        r=csv.reader(fh); h=next(r); n=sum(1 for _ in r)
    print(f, '| rows:', n, '| cols:', len(h))
    print('   ', h)
