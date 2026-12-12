"""Rebuild the public CFTC extract. Run with --retrieve to use the network.
Default reads yearly archives in the current directory. Snapshot is never overwritten.
Source: CFTC, historical Legacy COT, Futures Only, 2015-25, all maturities.
"""
from collections import Counter,defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from urllib.request import Request,urlopen
import argparse,csv,io,json,zipfile

MAIN = {
 '042601':'UST 2y', '044601':'UST 5y', '043602':'UST 10y', '020601':'UST bond',
 '13874A':'E-mini S&P', '209742':'Nasdaq mini', '1170E1':'VIX',
 '099741':'EUR','097741':'JPY','096742':'GBP','090741':'CAD','232741':'AUD',
 '067651':'WTI','023651':'Natural gas','088691':'Gold','084691':'Silver','085692':'Copper',
 '002602':'Corn','005602':'Soybeans','001602':'SRW wheat','057642':'Live cattle','054642':'Lean hogs'
}
BASE = 'https://www.cftc.gov/files/dea/history/deacot{}.zip'
HEAD = ['date','code','open_interest','traders_noncomm_long','traders_noncomm_short',
        'gross4_long','gross4_short','gross8_long','gross8_short',
        'net4_long','net4_short','net8_long','net8_short']
def count(s):
    try:return int(s)
    except ValueError:return -1

def extract(folder,network):
    fields = [7,78,79,*range(101,109)]
    by = defaultdict(list)
    dates = set()
    market = defaultdict(set)
    raw = {}
    tallies = Counter()
    for year in range(2015,2026):
        url = BASE.format(year)
        if network:
            with urlopen(Request(url, headers={'User-Agent':'CFTC public aggregated COT study/1.0'}),timeout=60) as f:
                data = f.read()
        else:
            data = (folder/url.split('/')[-1]).read_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            member, = archive.namelist()
            raw[str(year)] = dict(url=url,member=member,sha256=sha256(data).hexdigest())
            reader = csv.reader(io.StringIO(archive.read(member).decode('latin1')))
            header = [c.strip() for c in next(reader)]
            assert header[3]=='CFTC Contract Market Code'
            assert header[7]=='Open Interest (All)'
            assert header[78:80]==['Traders-Noncommercial-Long (All)','Traders-Noncommercial-Short (All)']
            for j in range(8):
                h=''.join(header[101+j].lower().split())
                assert h.startswith('concentration-'+('gross' if j<4 else 'net'))
                assert ('=4' if j%4<2 else '=8') in h
                assert h.endswith(('short' if j%2 else 'long')+'(all)')
            for x in reader:
                date,code = x[2].strip(),x[3].strip()
                assert len(date)==10 and date.startswith(str(year))
                dates.add(date)
                tallies['total']+=1
                if min(count(x[78]),count(x[79]))<8:
                    continue
                tallies['pass_count_screen']+=1
                row = [date,code]+[str(int(x[j])) if j<=79 else format(Decimal(x[j]),'.1f') for j in fields]
                assert all(Decimal(x[j])==Decimal(row[k+2]) for k,j in enumerate(fields))
                assert int(row[2])>0
                by[code].append(row)
                market[code].add(x[0].strip())
    for code,rows in by.items():
        assert len(rows)==len({r[0] for r in rows})
    keep=sorted(c for c in by if len(by[c])==len(dates))
    assert set(MAIN)<=set(keep)
    rows=sorted(r for c in keep for r in by[c])
    ss=io.StringIO()
    writer=csv.writer(ss,lineterminator='\n')
    writer.writerow(HEAD)
    writer.writerows(rows)
    snap=ss.getvalue().encode('utf8')
    meta=dict(source='US Commodity Futures Trading Commission, Legacy Futures Only, all maturities',
              site='https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm',
              definitions='https://www.cftc.gov/MarketReports/CommitmentsofTraders/ExplanatoryNotes/index.htm',
              copyright='https://www.cftc.gov/WebPolicy/index.htm',
              panel='Every report date present, both noncommercial directional trader counts >=8 each week.',
              primary=MAIN,input=raw,source_rows=dict(tallies),weeks=len(dates),releases=[min(dates),max(dates)],
              included={c:sorted(market[c]) for c in keep},units='integer open interest and trader counts; all concentration columns in percentage points',
              output_rows=len(rows),sha256=sha256(snap).hexdigest())
    return snap,meta

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--retrieve',action='store_true')
    p.add_argument('--archives',type=Path,default=Path('.'))
    p.add_argument('--destination',type=Path,default=Path('rebuilt'))
    args=p.parse_args()
    dest=args.destination
    dest.mkdir(exist_ok=True)
    if dest.resolve()==Path(__file__).resolve().parent:
        raise SystemExit('Use a separate folder for the rebuilt copy.')
    data,meta=extract(args.archives,args.retrieve)
    (dest/'weekly.csv').write_bytes(data)
    (dest/'sources.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
    print(meta['weeks'],len(meta['included']),meta['output_rows'],meta['sha256'])
    old=Path(__file__).resolve().parent/'weekly.csv'
    if old.is_file():
        assert data==old.read_bytes(),'Source revisions or schema changes. Inspect the rebuilt copy.'
        print('Eligible fields match the snapshot exactly.')
        ref=json.loads(old.with_name('sources.json').read_text(encoding='utf8'))
        print('Revised raw archives:',[y for y,row in meta['input'].items() if row!=ref['input'][y]])
