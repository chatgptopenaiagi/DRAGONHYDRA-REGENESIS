"""Matched decisive-strength models and independently audited score-grid references."""
import math
from collections import Counter,defaultdict
from itertools import groupby
from source import LABELS,available,canonical,digest
def outcome(g):return 0 if g[0]>g[1] else 2 if g[0]<g[1] else 1
def draw_model(r,p0,kind):
    if not math.isfinite(r) or r<=0 or not 0<p0<1:raise ValueError('invalid draw parameters')
    if kind=='constant':draw=p0
    elif kind=='davidson':
        mass=(2*p0/(1-p0))*math.sqrt(r)
        draw=mass/(1+r+mass)
    else:raise ValueError('unknown draw family')
    away=(1-draw)/(1+r)
    return (r*away,draw,away)
def pmf(rate,cut):
    if not math.isfinite(rate) or rate<0:raise ValueError('invalid rate')
    a=[math.exp(-rate)]
    for k in range(1,cut+1):a.append(a[-1]*rate/k)
    return a
def independent_grid(h,a,cfg):
    hp=pmf(h,cfg['max_goals']);ap=pmf(a,cfg['max_goals'])
    mass=sum(hp)*sum(ap)
    if abs(1-mass)>cfg['tail_tolerance']:raise ValueError('tail tolerance exceeded')
    draw=sum(x*y for x,y in zip(hp,ap))
    below=0.;home=0.
    for x,y in zip(hp,ap):
        home+=x*below;below+=y
    return (home,draw,mass-home-draw),mass
def correct(h,a,rho,grid):
    if not math.isfinite(rho) or min(1-h*a*rho,1+h*rho,1+a*rho,1-rho)<0:raise ValueError('negative DC cell')
    vals,mass=grid
    change=math.exp(-h-a)*h*a*rho
    p=((vals[0]+change)/mass,(vals[1]-2*change)/mass,(vals[2]+change)/mass)
    if min(p)<0 or not math.isclose(sum(p),1,rel_tol=0,abs_tol=1e-12):raise ValueError('invalid outcome probabilities')
    return p
def elo(history,c):
    rating=defaultdict(lambda:c['initial'])
    for _,dayrows in groupby(history,key=lambda t:t[0].day):
        gains=Counter()
        for f,v in dayrows:
            y=outcome(v.goals)
            if y==1:continue
            r=10**((rating[f.home]+c['home_adv']-rating[f.away])/c['scale'])
            gain=c['k']*((1 if y==0 else 0)-r/(1+r))
            gains[f.home]+=gain;gains[f.away]-=gain
        for tm,dx in gains.items():rating[tm]+=dx
    return rating
class RateState:
    def __init__(self,history,day,half,c):
        self.c=c;self.n=0.;self.hg=0.;self.ag=0.;self.teams=defaultdict(lambda:[0.,0.,0.])
        for f,v in history:
            w=1. if half==0 else 2**(-(day-f.day).days/half)
            h,a=v.goals
            self.n+=w;self.hg+=w*h;self.ag+=w*a
            for key,sc,conc in [((f.home,'h'),h,a),((f.away,'a'),a,h)]:
                t=self.teams[key];t[0]+=w;t[1]+=w*sc;t[2]+=w*conc
    def rates(self,f):
        c=self.c;lp=c['league_prior_games'];tp=c['team_prior_games']
        h=self.teams[(f.home,'h')];a=self.teams[(f.away,'a')]
        def value(total,prior,att,opp):
            mu=(total+lp*prior)/(self.n+lp)
            v=(att[1]+tp*mu)/(att[0]+tp)*(opp[2]+tp*mu)/(opp[0]+tp)/mu
            return max(c['rate_min'],min(c['rate_max'],v))
        return value(self.hg,c['home_prior'],h,a),value(self.ag,c['away_prior'],a,h)
GROUPS=('uniform','frequency','constant','davidson','static_poisson','dynamic_poisson','static_dc','dynamic_dc')
def config_grid(p):
    c=p['model']['scores'];draw=p['model']['rating']['draw_grid']
    return {'uniform':['fixed'],'frequency':['fixed'],'constant':[str(z) for z in draw],'davidson':[str(z) for z in draw],
            'static_poisson':['0/0'],'dynamic_poisson':[f'{h}/0' for h in c['half_lives_days']],
            'static_dc':[f'0/{r}' for r in c['rho_grid']],
            'dynamic_dc':[f'{h}/{r}' for h in c['half_lives_days'] for r in c['rho_grid']]}
class State:
    def __init__(self,records,cutoff,p):
        c=p['model']['scores'];self.rating_cfg=p['model']['rating']; self.grid_cfg=c
        hist=available(records,cutoff);self.ratings=elo(hist,self.rating_cfg);self.n=len(hist)
        self.evidence=digest(canonical([[f.key,str(v.eligible),v.goals] for f,v in hist]))
        self.states={h:RateState(hist,cutoff,h,c) for h in [0,*c['half_lives_days']]}
        counts=Counter(outcome(v.goals) for f,v in hist)
        self.frequency=tuple((counts[i]+1)/(3+self.n) for i in range(3))
    def predict(self,f,grid):
        c=self.rating_cfg;delta=self.ratings[f.home]+c['home_adv']-self.ratings[f.away];r=10**(delta/c['scale'])
        cache={}
        result={}
        for group,options in grid.items():
            vals={}
            for opt in options:
                if group=='uniform':v=(1/3,)*3
                elif group=='frequency':v=self.frequency
                elif group in ('davidson','constant'):v=draw_model(r,float(opt),group)
                else:
                    hs,rs=opt.split('/');half=int(hs)
                    if half not in cache:
                        h,a=self.states[half].rates(f);cache[half]=(h,a,independent_grid(h,a,self.grid_cfg))
                    h,a,base=cache[half];v=correct(h,a,float(rs),base)
                vals[opt]=v
            result[group]=vals
        return result,delta
def entropy(p):return -sum(x*math.log2(x) for x in p if x)
def signals(a,b):
    if any(not math.isfinite(x) or x<0 for x in (*a,*b)) or any(abs(sum(v)-1)>1e-12 for v in (a,b)):
        raise ValueError('invalid component probability')
    mix=tuple((x+y)/2 for x,y in zip(a,b))
    js=sum(.5*x*math.log2(x/m) for v in (a,b) for x,m in zip(v,mix) if x)
    gap=entropy(mix)-.5*(entropy(a)+entropy(b))
    if abs(js-gap)>1e-12:raise ValueError('JS identity failed')
    tv=.5*sum(abs(x-y) for x,y in zip(a,b))
    h=entropy(mix)/math.log2(3);sj=math.sqrt(max(0,js))
    return mix,dict(tv=tv,js=max(0,js),entropy=h,entropy_gap=max(0,gap),confidence=1-max(mix),
                    sqrt_js=sj,half_entropy_tv=(h+tv)/2,half_entropy_sqrt_js=(h+sj)/2)
