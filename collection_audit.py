"""Independent small-matrix and panel checks, no imports from the generators.

All matrix tests use exact arithmetic in quadratic fields. The weekly check
uses a separate decimal implementation and threshold reachability on the grid.
"""
from collections import defaultdict
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from math import isqrt
import csv
import json
import hashlib

ROOT = Path(__file__).resolve().parent


class Quad:
    """a + b sqrt(rad) in a single test. No values survive a field change."""
    rad = 2

    def __init__(self,a,b=0):
        self.a,self.b=F(a),F(b)

    def __add__(self,o):
        if not isinstance(o,Quad):return Quad(self.a+o,self.b)
        return Quad(self.a+o.a,self.b+o.b)
    __radd__=__add__
    def __neg__(self):return Quad(-self.a,-self.b)
    def __sub__(self,o):return self+(-o)
    def __rsub__(self,o):return (-self)+o

    def __mul__(self,o):
        if not isinstance(o,Quad):return Quad(self.a*o,self.b*o)
        return Quad(self.a*o.a+self.rad*self.b*o.b,self.a*o.b+self.b*o.a)
    __rmul__=__mul__

    def inv(self):
        norm=self.a*self.a-self.rad*self.b*self.b
        return Quad(self.a/norm,-self.b/norm)

    def __truediv__(self,o):
        return self*(o.inv() if isinstance(o,Quad) else F(1)/o)
    def __rtruediv__(self,o):return self.inv()*o

    def sign(self):
        a,b=self.a,self.b
        if not b:return int(a>0)-int(a<0)
        if not a or a*b>0:return 1 if b>0 else -1
        h=a*a-self.rad*b*b
        return (int(h>0)-int(h<0))*(1 if a>0 else -1)


def psd(M):
    # Fraction-free elimination, retaining semidefinite pivots.
    if not M:return True
    p=M[0][0]
    if p.sign()<0:return False
    if p.sign()==0:
        return all(x.sign()==0 for x in M[0]) and psd([r[1:] for r in M[1:]])
    return psd([[p*M[i][k]-M[i][0]*M[0][k] for k in range(1,len(M))]
                for i in range(1,len(M))])


def small_matrices():
    cases=n=0
    for a in product(range(1,4),repeat=2):
        C=sum(x*x for x in a)
        for low in product(*[range(x+1) for x in a]):
            B=sum(x*x for x in low)
            P=sum(x*y for x,y in zip(a,low))
            for tail in (0,1,2,3):
                T=tail**2
                if P<=T or (T==0 and B==C):continue
                g=(C+B+2*T)**2-4*(P-T)**2
                if isqrt(g)**2==g:
                    Quad.rad=2
                    rt=Quad(isqrt(g))
                else:
                    Quad.rad=g
                    rt=Quad(0,1)
                r=(C-B+rt)/4
                v=(P-T)/(2*r+B+T)
                d=r*(1-v)/(1+v)
                alpha=(r+d)/(r+d-T)
                beta=(r-d)/(r-d+T)
                M=[[Quad(0) for _ in range(3)] for _ in range(3)]
                for i,j in product(range(2),repeat=2):
                    M[i][j]=(alpha*a[i]*a[j]+beta*low[i]*low[j])/2
                M[2][2]=d
                assert psd(M)
                cases+=1
                for y in product(range(low[0],a[0]+1),range(low[1],a[1]+1),range(-tail,tail+1)):
                    for sign in (1,-1):
                        X=[[r*int(i==j)+sign*(M[i][j]-y[i]*y[j])
                            for i in range(3)] for j in range(3)]
                        assert psd(X),(a,low,tail,y,sign)
                        n+=1
    print('Exact quadratic-field report tests',cases,'endpoint specifications,',n,'matrix error inequalities')


def state_value(V,d,c):
    # Direct evaluation in 65 decimal digits, with total normalized to one.
    L,T=D(V[d])/V[-1],D(1)-D(V[c])/V[-1]
    if L<=T:return D(1)
    if d==c==len(V)-1:return D(0)
    return (1-L-T+((1+L+T)**2-4*(L-T)**2).sqrt())/2


def read(name):
    with (ROOT/name).open(encoding='utf8',newline='') as f:
        yield from csv.DictReader(f)


def independent():
    meta=json.loads((ROOT/'sources.json').read_text(encoding='utf8'))
    assert meta['sha256']==hashlib.sha256((ROOT/'weekly.csv').read_bytes()).hexdigest()
    bydate=defaultdict(dict)
    for rec in read('weekly.csv'):
        t,c=rec['date'],rec['code']
        if c not in meta['primary']:continue
        load=sum(2*D(rec['net4_'+side])-D(rec['net8_'+side]) for side in ('long','short'))
        assert load>0 and load*10==int(load*10)
        bydate[t][c]=int(load*10)**2
    costs={}
    for rec in read('collection.csv'):
        key=(rec['date'],int(rec['reduction_pct']),int(rec['local_price']))
        assert key not in costs
        costs[key]=tuple(int(rec[s]) for s in ('cost','measured','links','measure_all_linked','link_all_first'))
    assert len(costs)==574*12 and len(bydate)==574
    # Use decimal bisection for the priority constant instead of the integer
    # polynomial score comparisons in the generator.
    x,y=D(0),D('0.5')
    for _ in range(195):
        v=(x+y)/2
        if 4*v**3-6*v**2-v+1>0:x=v
        else:y=v
    theta=(1+x)/(1-x)
    gaps=0
    previous_rows={}
    row_tags=set()
    for rec in read('sequences.csv'):
        t=rec['date']
        w=bydate.pop(t)
        previous_rows[t]=(w,rec)
        codes=sorted(w,key=lambda c:(-w[c],c))
        assert rec['ranked_codes'].split()==codes
        V=[sum(w[x] for x in codes[:i]) for i in range(23)]
        points=[(d,c) for d in range(23) for c in range(max(1,d),23)]
        vals={q:state_value(V,*q) for q in points}
        # Form the sorted list of all operations directly.
        ops=[(D(w[c]),'M') for c in codes]+[(theta*w[c],'C') for c in codes[1:]]
        ordered=''.join(s for _,s in sorted(ops,reverse=True))
        assert ordered==rec['simple_path']
        for p,price in product((0,10,25,50),(1,2,4)):
            ok=[(price*d+c-1,d,c-1) for (d,c),v in vals.items()
                if (v<1 if not p else 100*v<=100-p+D('1e-52'))]
            ans=min(ok)+(min(k for k,d,q in ok if d==q+1),min(k for k,d,q in ok if q==21))
            assert costs.pop((t,p,price))==ans,(t,p,price,ans)
        levels=[[z for z in points if sum(z)==k+1] for k in range(44)]
        floor={z:int(v*10**15+D('1e-40')) for z,v in vals.items()}
        opt=[min(floor[z] for z in row) for row in levels]
        assert opt==[int(rec['opt_floor_1e15_k'+str(k)]) for k in range(44)]
        limit=int(rec['best_gap_1e15'])
        assert limit>=0
        if limit:gaps+=1
        # Reachability strictly below the proposed bottleneck would disprove it.
        previous={(-1,1)}
        for k,row in enumerate(levels):
            previous={(d,c) for d,c in row if floor[d,c]-opt[k]<limit
                      and ((d-1,c) in previous or (d,c-1) in previous)}
        assert not previous
        for mode in ('best','simple'):
            path=rec[mode+'_path']
            assert len(path)==43 and set(path)=={'C','M'}
            sequence=[(path[:k].count('M'),1+path[:k].count('C')) for k in range(44)]
            assert sequence[-1]==(22,22)
            exact=max(floor[s]-opt[k] for k,s in enumerate(sequence))
            assert exact==int(rec[mode+'_gap_1e15'])
            if mode=='simple':
                r=max(vals[s]/min(vals[z] for z in levels[k]) for k,s in enumerate(sequence[:-1]))
                upper=D(rec['simple_ratio_upper_1e9'])/10**9
                assert r<=upper and upper-r<D('0.0000000011')
    assert not costs and not bydate and gaps==87
    dates=sorted(previous_rows)
    kinds=['Budget known','Current list','Current scores','Prior list','Prior scores']
    for rec in read('vintages.csv'):
        t,kind=rec['date'],rec['rule']
        i=dates.index(t)
        assert 261<=i<574 and kind in kinds and (t,kind) not in row_tags
        row_tags.add((t,kind))
        cur,check=previous_rows[t]
        source=previous_rows[dates[i-int(kind.startswith('Prior'))]][1]
        assert source['ranked_codes']==rec['ranked_codes']
        if kind=='Budget known':
            assert not rec['path']
            values=[int(check['opt_floor_1e15_k'+str(k)]) for k in range(44)]
        else:
            assert rec['path']==source['best_path' if kind.endswith('list') else 'simple_path']
            ids=rec['ranked_codes'].split()
            quantities=[sum(cur[x] for x in ids[:j]) for j in range(23)]
            values=[]
            for k in range(44):
                local=rec['path'][:k].count('M')
                v=state_value(quantities,local,1+k-local)
                values.append(int(v*10**15+D('1e-40')))
        assert values==[int(rec['error_floor_1e15_k'+str(k)]) for k in range(44)]
    assert len(row_tags)==313*5
    print('Rechecked 68,860 errors for five rules, 313 weeks, 44 budgets.')
    print('Independent 65-digit check of 6,888 target and cost choices and 574 sequences.')
    print('Dates when no fixed sequence attains every optimum',gaps)


if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not use -O.')
    small_matrices()
    with localcontext() as ctx:
        ctx.prec=65
        independent()
