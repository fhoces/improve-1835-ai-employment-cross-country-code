import sys, pandas as pd, glob
for f in sorted(glob.glob(sys.argv[1]+'/*.csv')):
    d = pd.read_csv(f, usecols=['ISCO2C','G_Q04'], dtype=str)
    v = d['ISCO2C'].str.strip()
    num = pd.to_numeric(v, errors='coerce')
    print(f.split('/')[-1], len(d), 'ISCO2C valid 2-digit:', int(((num>=1)&(num<=96)).sum()), 'distinct:', num[(num>=1)&(num<=96)].nunique(), 'top raw:', v.value_counts().head(3).to_dict())
