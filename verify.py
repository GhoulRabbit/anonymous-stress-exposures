"""All tables and figure coordinates. Python 3.10+, standard library, no network.
Run python verify.py to repeat the calculations. Use --export DIR for new files.
The CFTC reports positions, not service providers. Every mapping to an operational
shock is a scenario. The thresholds and rounding bounds use integer arithmetic.
"""
import argparse,csv,hashlib,io,itertools,json,math,statistics,sys
from fractions import Fraction as F
from decimal import Decimal
from pathlib import Path
from collections import defaultdict, Counter
sys.dont_write_bytecode=True
from extract import MAIN,HEAD
base=Path(__file__).resolve().parent
median=statistics.median
mean=statistics.fmean
sqrt=math.sqrt
def read():
    meta=json.loads((base/'sources.json').read_text(encoding='utf8'))
    blob=(base/'weekly.csv').read_bytes()
    assert hashlib.sha256(blob).hexdigest()==meta['sha256']
    assert MAIN==meta['primary']
    data=defaultdict(dict)
    r=csv.reader(io.StringIO(blob.decode('utf8')))
    assert next(r)==HEAD
    for t,c,op,nl,ns,*fields in r:
        assert int(op)>0 and min(int(nl),int(ns))>=8 and c not in data[t]
        pp=[int(Decimal(v)*10) for v in fields]
        assert all(Decimal(v)*10==q for v,q in zip(fields,pp))
        gl,gs,hl,hs,l,s,p,q=pp
        assert 0<=l<=p<=1000 and 0<=s<=q<=1000
        a,b=2*l-p,2*s-q
        assert min(a,b)>=0
        # Each entry except OI is in 1/20 percentage point units. Scaling
        # the footprint columns by two would have no effect on their ranks.
        data[t][c]=(a+b,abs(a-b),2*(p+q),2*(hl+hs),int(op))
    assert len(data)==meta['weeks']==574
    assert all(set(v)==set(meta['included']) for v in data.values())
    print('Source rows / count screen / complete panel',meta['source_rows']['total'],
          meta['source_rows']['pass_count_screen'],meta['output_rows'])
    print('Snapshot SHA-256',meta['sha256'])
    return dict(sorted(data.items()))
def sq4(W,M):
    """4 R^2 in the integer units of the argument."""
    return W**2 if 2*M<=W else 4*M*(W-M)
def fit(ws):
    if sum(w>0 for w in ws)<=1:return 0.
    l,r=0.,float(sum(ws))
    for _ in range(54):
        m=(l+r)/2
        if sum(x/(x+m) for x in ws)>1:l=m
        else:r=m
    return (l+r)/2
def upper_trace(ws):
    return sum(map(sqrt,ws))**2
def joined(w,order,k):
    return [sum(w[c] for c in order[:k+1])]+[w[c] for c in order[k+1:]]
def disjoint(ws,k):
    return [sum(ws[2*i:2*i+2]) for i in range(k)]+ws[2*k:]
def inc(x):
    return list(itertools.accumulate(x))
def hits(s):
    # Budgets start at 0. First strict improvement, then >= 10%, 25%, 50%.
    f=s[0]
    assert f>0 and s[-1]==0
    return [next(j for j,x in enumerate(s) if x<f)]+[
      next(j for j,x in enumerate(s) if b*b*x<=a*a*f) for a,b in ((9,10),(3,4),(1,2))]
def bounds(a,err):
    # a is sorted. The weights are squared AFTER applying an amplitude box.
    lo=inc([max(0,t-err)**2 for t in a])
    hi=inc([(t+err)**2 for t in a])
    assert hi[0]<lo[-1]-lo[0]  # no dominant singleton anywhere in this box
    # For min/max share, respectively lower/raise the top, reverse the tail.
    def lower(j):return (lo[j],lo[j]+hi[-1]-hi[j])
    def upper(j):return (hi[j],hi[j]+lo[-1]-lo[j])
    def times(pair):
        out=[]
        for a,b in [(1,1),(9,10),(3,4),(1,2)]:
            for j in range(len(lo)):
                M,W=pair(j)
                if (2*M>W if a==b else b*b*sq4(W,M)<=a*a*W**2):
                    out.append(j);break
        assert len(out)==4
        return out
    return times(upper),times(lower)
def week(w):
    ws=sorted(w.values(),reverse=True)
    W=sum(ws)
    q=[sq4(W,z) for z in inc(ws)]
    return W,q,hits(q)
def medseq(rows):return [median(col) for col in zip(*rows)]
def series(data):
    raw=io.StringIO()
    out=csv.writer(raw,lineterminator='\n')
    out.writerow(['date','universe','markets','total_sq_20ths','max_sq_20ths','radius_pp2',
      'first','cut10','cut25','cut50','fit_radius_pp2','safe_trace_pp2','gain5','gain10',
      'first_lb','first_ub','cut50_lb','cut50_ub'])
    names=list(MAIN)
    broad=list(next(iter(data.values())))
    summaries=[]
    first=Counter()
    budget=defaultdict(list)
    boxes=[]
    dates=list(data)
    years=defaultdict(list)
    latent={}
    comparison=defaultdict(list)
    for label,group,col in [('Crossed',names,0),('Parallel',names,1),
                             ('Excl. composites',[c for c in broad if '+' not in c],0),
                             ('All series',broad,0)]:
        obs=[]
        for t,v in data.items():
            w={c:v[c][col]**2 for c in group}
            order=sorted(group,key=lambda c:(-w[c],c))
            a=[v[c][col] for c in order]
            W,q,h=week(w)
            m=max(w.values())
            r0=sqrt(q[0])/800
            f0=fit(list(w.values()))/400
            s0=upper_trace(w.values())/400
            gain=lambda k:100*(1-sqrt(q[k]/q[0]))
            obs.append([m/W,r0,f0/r0,*h,gain(5),gain(10)])
            b=['']*4
            comparison[t].append(r0)
            if label=='Crossed':
                assert 2*m<W
                first[h[0]]+=1
                low,high=bounds(a,3)
                assert all(l<=j<=u for l,j,u in zip(low,h,high))
                b=[low[0],high[0],low[3],high[3]]
                boxes.append([*low,*high])
                latent[t]=w
                years[t[:4]].append([r0,*h,gain(10)])
                for k in range(22):
                    J=joined(w,order,k)
                    assert sum(J)==W and J[0]==max(J)
                    ff=fit(J)/400
                    ss=upper_trace(J)/400
                    budget[k].append([gain(k),100*(1-ff/f0),100*(s0-ss)/(s0-W/400),
                                     100*J[0]/W,100*(q[k]<q[0]),100*(4*q[k]<=q[0])])
            out.writerow([t,label,len(group),W,m,format(r0,'.6f'),*h,format(f0,'.6f'),
                          format(s0,'.6f'),format(gain(5),'.6f'),format(gain(10),'.6f'),*b])
        x=medseq(obs)
        summaries.append([label,len(group),*x,sum(row[0]>.5 for row in obs)])
    print('Universe n medians(max_share R F/R first k10 k25 k50 gain5 gain10) #dominant')
    for row in summaries:print(row[:2],['%.4f'%v for v in row[2:]])
    print('First improvement',dict(sorted(first.items())))
    print('Ratio of crossed to parallel radii, median of paired ratios',
          median(r[0]/r[1] for r in comparison.values()))
    print('Rounding bounds low / high medians',medseq(boxes),'point widths',
          [sum(r[j]==r[j+4] for r in boxes) for j in range(4)])
    print('Annual medians R, first, k10, k25, k50, gain10')
    for y,v in years.items():print(y,len(v),*[round(x,3) for x in medseq(v)])
    bc={k:[mean(z) for z in zip(*u)] for k,u in budget.items()}
    print('Budget mean % gains free, fit, excess trace, top share, positive, >=50')
    for k,r in bc.items():print(k,*[round(v,4) for v in r])
    loo={}
    for c in names:
        x=[week({k:v for k,v in w.items() if k!=c})[2] for w in latent.values()]
        loo[c]=medseq(x)
    print('Omit-one ranges',[(min(z),max(z)) for z in zip(*loo.values())])
    print('Omit-one individual',loo)
    return raw.getvalue(),summaries,bc,latent,years
def policies(data,latent):
    dates=list(data)
    train=[t for t in dates if t<'2020']
    test=[t for t in dates if t>='2020']
    print('Design weeks / evaluation weeks',len(train),len(test))
    def rank(hist,j):
        return sorted(MAIN,key=lambda c:(-sum(data[d][c][j]**2 for d in hist),c))
    static={'Frozen':rank(train,0),'Net size':rank(train,2),'Gross size':rank(train,3)}
    for k,p in static.items():print('Ranking',k,', '.join(MAIN[c] for c in p))
    scores=defaultdict(list)
    rows=io.StringIO()
    out=csv.writer(rows,lineterminator='\n')
    out.writerow(['date','links','rule','gain_pct','gain_fit_pct','gain_excess_trace_pct','top_share_pct'])
    for t in test:
        i=dates.index(t)
        w=latent[t]
        W,q,h=week(w)
        r0=sqrt(q[0])
        f0=fit(list(w.values()))
        t0=upper_trace(w.values())-W
        curr=rank([t],0)
        one=rank([dates[i-1]],0)
        yr=rank(dates[i-52:i],0)
        for k in (5,10):
            plans={key:joined(w,order,k) for key,order in
                   [('Current',curr),('Previous',one),('Trailing year',yr),*static.items()]}
            plans['Pairs']=disjoint([w[c] for c in curr],k)
            plans['Cycle']=joined(w,curr,k-1)
            for key,z in plans.items():
                assert sum(z)==W
                M=max(z)
                v=[100*(1-sqrt(sq4(W,M))/r0),100*(1-fit(z)/f0),
                   100*(1-(upper_trace(z)-W)/t0),100*M/W]
                assert q[k]<=sq4(W,M)
                scores[key,k].append(v)
                out.writerow([t,k,key,*[format(x,'.6f') for x in v]])
    report={}
    for key,r in scores.items():
        cols=list(zip(*r))
        report[key]=[mean(cols[0]),median(cols[0]),100*sum(x>0 for x in cols[0])/len(r),
                     mean(cols[1]),mean(cols[2])]
        print(key,*[round(x,3) for x in report[key]])
    return report,rows.getvalue()

def tables(summary,bc,report,years):
    result=['% Regenerated by verify.py from weekly.csv.']
    def macro(name,rows):
        result.append(r'\newcommand{'+chr(92)+name+'}{%')
        result.extend(' & '.join(map(str,row))+r' \\' for row in rows)
        result.append('}')
    def g(x):return format(x,'g')
    macro('UniverseRows',[[t,n,f'{100*m:.1f}',f'{r:.1f}',f'{f:.2f}',g(i),g(a),g(b),g(c),num]
          for t,n,m,r,f,i,a,b,c,_,__,num in summary])
    macro('AnnualRows',[[y,len(v),f'{z[0]:.1f}',*map(g,z[1:5]),f'{z[-1]:.1f}']
          for y,v in years.items() for z in [medseq(v)]])
    macro('BudgetRows',[[k,*[f'{v:.2f}' for v in bc[k]]] for k in [0,1,2,3,4,5,7,9,10,13,15,18,20,21]])
    macro('DesignRows',[[k,t,*[f'{v:.2f}' for v in report[t,k]]] for k in [5,10]
          for t,j in report if j==k])
    for j,name in enumerate(['Free','Fit','Cover']):
        result.append(r'\newcommand{\Curve'+name+'}{'+' '.join(
            f'({k},{max(v[j],0):.6f})' for k,v in bc.items())+'}')
    return '\n'.join(result)+'\n'
def psd(A):
    """Exact LDL test with zeros, for symmetric rational matrices."""
    while A:
        x=A[0][0]
        if x<0 or (x==0 and any(A[0])):return False
        A=[[A[i][j]-(A[i][0]*A[0][j]/x if x else 0)
            for j in range(1,len(A))] for i in range(1,len(A))]
    return True
def partition(ws,edges):
    comp=[{i} for i in range(len(ws))]
    for i,j in edges:
        a=next(z for z in comp if i in z)
        b=next(z for z in comp if j in z)
        if a!=b:a.update(b);comp.remove(b)
    return sorted([sum(ws[j] for j in z) for z in comp],reverse=True)
def sanity():
    num=0;sg=0;gr=0
    for n in range(2,6):
        for a in itertools.combinations_with_replacement(range(1,5),n):
            w=[z*z for z in reversed(a)]
            W,M=sum(w),max(w)
            R4=sq4(W,M)
            # Test the compression inequalities at the next rational >= R
            # and sharpness for this center just below R, on all signs.
            den=10**6
            lo=math.isqrt(R4*den*den)
            hi=lo+int(lo*lo<R4*den*den)
            x=list(reversed(a))
            diag=[F(W,2)]*n if 2*M<=W else [F(M)]+[F(W-M)]*(n-1)
            for signs in itertools.product([-1,1],repeat=n-1):
                y=[x[i]*v for i,v in enumerate((1,*signs))]
                def ok(t):
                    return all(psd([[(t if i==j else 0)+d*(F(y[i]*y[j])-(diag[i] if i==j else 0))
                                   for j in range(n)] for i in range(n)]) for d in (-1,1))
                assert ok(F(hi,2*den)) and not ok(F(hi-1,2*den))
                sg+=1
            f=fit(w)
            assert abs(sum(t/(f+t) for t in w)-1)<1e-12
            assert 2*f+1e-10>=sqrt(R4) and f<=sqrt(R4)+1e-10
            oracle=max(4*sum(z)*(W-sum(z)) for i in range(n+1) for z in itertools.combinations(w,i))
            assert oracle<=R4 and R4*8<=oracle*9
            if n<=5:
                edges=list(itertools.combinations(range(n),2))
                for k in range(len(edges)+1):
                    j=min(n,k+1)
                    top=inc([sum(w[:j])]+w[j:]+[0]*n)
                    for E in itertools.combinations(edges,k):
                        v=partition(w,E)
                        assert all(b<=o for b,o in zip(inc(v),top))
                        if k>=3 and k<=n:
                            z=min(max(partition(w,E[:l]+E[l+1:])) for l in range(k))
                            assert z<=sum(w[:k])
                        gr+=1
            num+=1
    assert hits([100,100,81,16,0])==[2,2,3,3]
    print('Weight profiles, signed matrix checks, graph checks',num,sg,gr)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--export',type=Path)
    opts=p.parse_args()
    if not __debug__:raise SystemExit('Use standard Python without -O.')
    data=read()
    weekly,summ,bc,latent,years=series(data)
    report,plans=policies(data,latent)
    files={'results.csv':weekly,'policies.csv':plans,'tables.tex':tables(summ,bc,report,years)}
    if opts.export:
        assert opts.export.resolve()!=base
        opts.export.mkdir(exist_ok=True)
        for name,txt in files.items():(opts.export/name).write_text(txt,encoding='utf8',newline='\n')
        print('Exported calculated outputs.')
    else:
        for name,txt in files.items():
            assert txt==(base/name).read_text(encoding='utf8'),name
            print(name,'exact text match',hashlib.sha256(txt.encode()).hexdigest())
        sanity()
        print('All deterministic checks passed. No actual provider assignments observed.')
if __name__=='__main__':main()
