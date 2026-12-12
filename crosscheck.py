"""Cross-check weekly.csv against the CFTC Public Reporting Environment (PRE).
Optional, online. Does not change any input. Compares all 11 numeric fields.
"""
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from decimal import Decimal
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv, io, time
base='https://publicreporting.cftc.gov/resource/6dca-aqww.csv'
date='report_date_as_yyyy_mm_dd'
code='cftc_contract_market_code'
cols=[date,code,'open_interest_all','traders_noncomm_long_all','traders_noncomm_short_all',
      'conc_gross_le_4_tdr_long','conc_gross_le_4_tdr_short','conc_gross_le_8_tdr_long','conc_gross_le_8_tdr_short',
      'conc_net_le_4_tdr_long_all','conc_net_le_4_tdr_short_all','conc_net_le_8_tdr_long_all','conc_net_le_8_tdr_short_all']
def compare(y):
    codes=','.join("'"+c+"'" for c in sorted({c for t,c in data}))
    q={'$select':','.join(cols),'$where':f"{date} between '{y}-01-01T00:00:00' and '{y}-12-31T23:59:59' AND {code} IN ({codes})",'$limit':5000}
    url=base+'?'+urlencode(q)
    for trial in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'CFTC public data crosscheck/1.0'}),timeout=45) as f:
                b=f.read()
            break
        except Exception as e:
            if trial==2: raise
            time.sleep(2**trial)
    r=csv.reader(io.StringIO(b.decode('utf-8-sig')))
    assert next(r)==cols
    seen=set()
    mismatched=[]
    for t,c,*fields in r:
        key=t[:10],c
        assert key in data and key not in seen,key
        seen.add(key)
        if list(map(Decimal,fields))!=data[key]: mismatched.append((key,fields,data[key]))
    assert len(seen)==sum(t.startswith(str(y)) for t,c in data),(y,len(seen))
    print(y,len(seen),len(mismatched),str(mismatched[:1])[:320],flush=True)
    return len(seen),len(mismatched)
if __name__=='__main__':
    with Path(__file__).with_name('weekly.csv').open(encoding='utf8') as f:
        r=csv.reader(f);next(r)
        data={(t,c):list(map(Decimal,fields)) for t,c,*fields in r}
    with ThreadPoolExecutor(2) as pool: totals=list(pool.map(compare,range(2015,2026)))
    print('Reports compared, mismatches:',tuple(map(sum,zip(*totals))))
