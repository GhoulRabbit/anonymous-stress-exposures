"""Joint collection and unknown stopping budgets, using only Python >= 3.10.

Run python collection.py, or use --export DIR to regenerate the result files.
Every cost and reachability test is an integer test. Normalized radii are
rounded DOWN in units of 1e-15 by integer square root. We check any ties at
that resolution algebraically. The panel fixes upper bounds, not provider IDs.
"""
from pathlib import Path
from collections import Counter
from statistics import median
from math import isqrt
import argparse
import csv
import hashlib
import io
import itertools
import sys

from verify import read, MAIN, base

SCALE = 10**15
TARGETS = ((0,1), (1,10), (1,4), (1,2))
PRICES = (1,2,4)
# The anchor is rank 1. C links one further market to that anchor.
# M measures the next market on the same ordering by upper weight.


def rad(V,d,c):
    """Normalized radius as (u+sqrt(b))/(2 W), W = V[-1]."""
    W,L,T = V[-1],V[d],V[-1]-V[c]
    U = V[c]-L
    if L<=T:
        return 2*W,0
    return U,U*U+4*U*(L+T)+16*L*T


def grid(V,d,c):
    u,b = rad(V,d,c)
    return (SCALE*u+isqrt(b*SCALE*SCALE))//(2*V[-1])


def equal(p,q):
    if p==q:
        return True
    a,b=p
    x,y=q
    # A nonzero integer difference of two integer square roots
    # is possible only if both radicals are integers.
    r,s=isqrt(b),isqrt(y)
    return r*r==b and s*s==y and a+r==x+s


def reaches(V,d,c,p,q):
    W,L,T=V[-1],V[d],V[-1]-V[c]
    return L>T and (q*(L-T))**2 >= p*W*((q-p)*W+q*(L+T))


def costs(V,p,q):
    """For every linked prefix, find the smallest sufficient local prefix."""
    n=len(V)-1
    plans=[]
    for c in range(n,0,-1):
        if not reaches(V,c,c,p,q):
            break
        l,r=0,c
        while l+1<r:
            h=(l+r)//2
            if reaches(V,h,c,p,q):
                r=h
            else:
                l=h
        assert reaches(V,r,c,p,q) and not reaches(V,r-1,c,p,q)
        plans.append((r,c-1))
    for price in PRICES:
        # At ties prefer fewer local measurements.
        out=min((k+price*d,d,k) for d,k in plans)
        both=min(k+price*(k+1) for d,k in plans)
        full=n-1+price*plans[0][0]
        assert out[0]<=min(both,full)
        yield price,(*out,both,full)


def link_next(a,b):
    """Decide theta*b > a by evaluating the decreasing cubic at (a-b)/(a+b)."""
    if b>=a:
        return True
    x,y=a-b,a+b
    f=4*x**3-6*x*x*y-x*y*y+y**3
    assert f
    return f>0


def simple(V):
    n=len(V)-1
    d,c=0,1
    path=''
    while d<n:
        if c<n and link_next(V[d+1]-V[d],V[c+1]-V[c]):
            c+=1
            path+='C'
        else:
            d+=1
            path+='M'
        assert d<=c
    assert c==n
    return path


def entries(path):
    d,c=0,1
    yield (d,c)
    for ch in path:
        assert ch in 'MC'
        c+=int(ch=='C')
        d+=int(ch=='M')
        assert d<=c
        yield (d,c)


def schedule(V):
    n=len(V)-1
    R={}
    levels=[[] for _ in range(2*n)]
    for c in range(1,n+1):
        for d in range(c+1):
            R[d,c]=grid(V,d,c)
            levels[d+c-1].append((d,c))
    oracle=[]
    for points in levels:
        opt=min(points,key=R.get)
        for t in points:
            if R[t]==R[opt]:
                assert equal(rad(V,*t),rad(V,*opt))
        oracle.append(R[opt])
    assert oracle[-1]==0 and min(oracle[:-1])>0
    assert all(a>=b for a,b in zip(oracle,oracle[1:]))
    # Dynamic program for the smallest maximum additive regret.
    dp={(0,1):(0,'')}
    def gap(t):
        return R[t]-oracle[sum(t)-1]
    for stage in levels[1:]:
        for d,c in stage:
            e=gap((d,c))
            dp[d,c]=min((max(e,dp[t][0]),dp[t][1]+ch)
                        for t,ch in [((d-1,c),'M'),((d,c-1),'C')] if t in dp)
    loss,path=dp[n,n]
    assert loss==max(gap(t) for t in entries(path))
    priority=simple(V)
    rg=sumgap=0
    for i,t in enumerate(entries(priority)):
        sumgap=max(sumgap,gap(t))
        # One-sided upper certificate (scaled by 1e9) with rounding outward.
        if oracle[i]:
            ratio=((R[t]+1)*10**9+oracle[i]-1)//oracle[i]
            rg=max(rg,ratio)
    assert rg<=1119866818
    return loss, path, sumgap, priority, rg, oracle


def pct(x):return f'{100*x:.5f}'



def vintages(obs):
    """Precommit the list before observing the current upper weights.

    All policies measure only inside their growing star. Other components
    are unmeasured singletons so their lower endpoints are zero.
    """
    out=io.StringIO()
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['date','rule','ranked_codes','path']+
                    ['error_floor_1e15_k'+str(k) for k in range(44)])
    allrows={}
    reference=None
    for i,(t,row) in enumerate(obs.items()):
        w={code:row[code][0]**2 for code in MAIN}
        rank=sorted(w,key=lambda x:(-w[x],x))
        v=list(itertools.accumulate((w[x] for x in rank),initial=0))
        _,p,_,s,_,opt=schedule(v)
        if i>=261:
            assert '2020'<=t[:4]<='2025'
            prior,before,ps=reference
            for label,order,path in [('Budget known',rank,None),
                                     ('Current list',rank,p),
                                     ('Current scores',rank,s),
                                     ('Prior list',prior,before),
                                     ('Prior scores',prior,ps)]:
                prefix=list(itertools.accumulate((w[x] for x in order),initial=0))
                series=[grid(prefix,*r) for r in entries(path)] if path else opt
                writer.writerow([t,label,' '.join(order),path or '',*series])
                assert all(a>=b for a,b in zip(series,series[1:]))
                assert series[0]==SCALE and series[-1]==0
                gap=[x-y for x,y in zip(series,opt)]
                assert min(gap)>=0
                allrows.setdefault(label,[]).append(
                    (*((SCALE-series[k]) for k in (13,26,39)),max(gap),sum(gap)))
        reference=rank,p,s

    lines=[r'\newcommand{\VintageRows}{%']
    for label,rows in allrows.items():
        assert len(rows)==313
        cols=list(zip(*rows))
        gains=[sum(col)/len(col) for col in cols[:3]]
        # Across weeks, median and nearest-rank 90th percentile of the worst
        # within-week error gap. Last number averages over the 42 interior stops.
        values=(*gains,median(cols[3]),sorted(cols[3])[281],sum(cols[4])/(42*313))
        line=label+' & '+' & '.join(f'{100*v/SCALE:.3f}' for v in values)+r'\\'
        print(line)
        lines.append(line)
    lines.append('}')
    return out.getvalue(),'\n'.join(lines)+'\n'

def generate(obs):
    cc=io.StringIO()
    pp=io.StringIO()
    cs=csv.writer(cc,lineterminator='\n')
    ps=csv.writer(pp,lineterminator='\n')
    cs.writerow(['date','reduction_pct','local_price','cost','measured','links',
                 'measure_all_linked','link_all_first'])
    ps.writerow(['date','ranked_codes','best_gap_1e15','best_path','simple_gap_1e15',
                 'simple_path','simple_ratio_upper_1e9']+['opt_floor_1e15_k'+str(i) for i in range(44)])
    runs=[]
    prices={(a,p,q):[] for a in PRICES for p,q in TARGETS}
    n=len(MAIN)
    for date,row in obs.items():
        order=sorted(MAIN,key=lambda i:(-row[i][0],i))
        w=[row[i][0]**2 for i in order]
        assert min(w)>0 and len(w)==22
        V=list(itertools.accumulate(w,initial=0))
        loss,path,sg,priority,rg,opt=schedule(V)
        runs.append((loss,sg,rg,date))
        ps.writerow([date,' '.join(order),loss,path,sg,priority,rg,*opt])
        for p,q in TARGETS:
            for price,t in costs(V,p,q):
                prices[price,p,q].append(t)
                cs.writerow([date,100*p//q,price,*t])
            c=next(i for i,x in enumerate(opt) if (x<SCALE if p==0 else q*x<=(q-p)*SCALE))
            assert c==prices[1,p,q][-1][0]
    print('Dates',len(runs),'with simultaneous exact optima',sum(l==0 for l,_,_,_ in runs))
    print('Bottleneck and simple-rule additive gaps in percentage points of initial radius')
    for i in (0,1,2):
        z=sorted(t[i] for t in runs)
        age=max(runs,key=lambda t:t[i])
        stats=(median(z),z[(9*len(z)+9)//10-1],z[-1])
        fmt=(lambda t:pct(t/SCALE)) if i<2 else (lambda t:f'{t/10**9:.9f}')
        print(('best gap','simple gap','simple ratio upper')[i],
              'median, p90, max, date of maximum', *map(fmt,stats),age[-1])
    table=[r'\newcommand{\JointRows}{%']
    print('Price, target, medians(cost,local,links,both,full), #strictly cheaper than both')
    for (price,p,q),t in prices.items():
        a=[median(x) for x in zip(*t)]
        better=sum(k<min(b,f) for k,d,c,b,f in t)
        print(price,100*p//q,a,better)
        label='Any' if not p else str(100*p//q)+r'\%'
        table.append(f'{price} & {label} & '+' & '.join(f'{x:g}' for x in a)+f' & {better}'+r'\\')
        assert len(t)==574
    table.append('}')
    history,tab=vintages(obs)
    return {'vintages.csv':history,'collection.csv':cc.getvalue(),'sequences.csv':pp.getvalue(),
            'collection.tex':'\n'.join(table)+'\n'+tab}


def main():
    if not __debug__: raise SystemExit('Use Python with assertions enabled.')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--export',type=Path)
    folder=ap.parse_args().export
    if folder:
        assert folder.resolve()!=base
        folder.mkdir(exist_ok=True,parents=True)
    for n,v in generate(read()).items():
        if folder:
            (folder/n).write_text(v,encoding='utf8',newline='\n')
        else:
            assert (base/n).read_text(encoding='utf8')==v
        print(n,hashlib.sha256(v.encode()).hexdigest())


if __name__=='__main__':
    main()
