"""Date-batched Bundesliga reference models. No private donor module is loaded."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import groupby
from math import sqrt

from instruments import count, ensemble, score_model, vector
from kernel import canonical, sha

LABELS = ('Home', 'Draw', 'Away')
MODELS = ('uniform','frequency','elo','poisson','ensemble')

@dataclass(frozen=True)
class Revision:
    eligible: date
    goals: tuple

@dataclass(frozen=True)
class Match:
    day: date
    home: str
    away: str
    versions: tuple

    @property
    def key(self):
        return sha(canonical([self.day.isoformat(), self.home, self.away]))

    def score_as_of(self, day):
        eligible = [r for r in self.versions if r.eligible <= day]
        return max(eligible, key=lambda r:r.eligible) if eligible else None

def validate(matches):
    keys = set()
    for m in matches:
        if not m.home or not m.away or m.home == m.away or m.key in keys:
            raise ValueError('invalid or duplicate match identity')
        keys.add(m.key)
        effective = set()
        for v in m.versions:
            if v.eligible <= m.day or v.eligible in effective:
                raise ValueError('revision requires a distinct date after the fixture')
            effective.add(v.eligible)
            if len(v.goals)!=2:
                raise ValueError('a score needs two goal counts')
            for g in v.goals: count(g)
    return sorted(matches,key=lambda m:(m.day,m.home,m.away))

def archive_matches(source):
    matches=[]
    for row in source['matches']:
        day=date.fromisoformat(row['date'])
        ft=(row.get('score') or {}).get('ft')
        versions=() if ft is None else (Revision(day+timedelta(days=1),tuple(ft)),)
        matches.append(Match(day,row['team1'],row['team2'],versions))
    return validate(matches)

def outcome(goals):
    h,a=goals
    return 'Home' if h>a else 'Away' if h<a else 'Draw'

def davidson(rating_home, rating_away, cfg):
    ratio=10**((rating_home+cfg['home_advantage']-rating_away)/cfg['scale'])
    tie=cfg['draw_mass']*sqrt(ratio)
    total=ratio+tie+1
    return vector((ratio/total,tie/total,1/total))

def history_on(matches, cutoff):
    history=[]
    for m in matches:
        if m.day>=cutoff:
            continue
        v=m.score_as_of(cutoff)
        if v is not None:
            history.append((m,v))
    return sorted(history,key=lambda item:(item[0].day,item[0].home,item[0].away))

class TeamState:
    def __init__(self, history, cfg):
        self.cfg=cfg
        self.n=len(history)
        self.counts=Counter()
        self.ratings=defaultdict(lambda:cfg['elo']['start'])
        self.venue=defaultdict(Counter)
        self.goals=Counter()
        for _,group in groupby(history,key=lambda item:item[0].day):
            gains=Counter()
            for match,revision in group:
                h,a=revision.goals
                winner=outcome((h,a))
                self.counts[winner]+=1
                self.goals.update(home=h,away=a)
                self.venue[(match.home,'home')].update(n=1,scored=h,conceded=a)
                self.venue[(match.away,'away')].update(n=1,scored=a,conceded=h)
                ph,pd,_=davidson(self.ratings[match.home],self.ratings[match.away],cfg['elo'])
                actual={'Home':1.0,'Draw':0.5,'Away':0.0}[winner]
                gain=cfg['elo']['k']*(actual-(ph+0.5*pd))
                gains[match.home]+=gain
                gains[match.away]-=gain
            for team,gain in gains.items():
                self.ratings[team]+=gain

    def rates(self, home, away):
        cfg=self.cfg['poisson']
        k=cfg['team_prior_games']
        prior=cfg['league_prior_games']
        def rate(side,attacking,defending):
            league=(self.goals[side]+prior*cfg['league_'+side+'_prior'])/(self.n+prior)
            attack=(attacking['scored']+k*league)/(attacking['n']+k)
            defense=(defending['conceded']+k*league)/(defending['n']+k)
            return attack*defense/league
        hs=self.venue[(home,'home')]
        av=self.venue[(away,'away')]
        return rate('home',hs,av),rate('away',av,hs)

    def predict(self,home,away):
        alpha=self.cfg['frequency']['alpha']
        freq=vector([(self.counts[label]+alpha)/(self.n+3*alpha) for label in LABELS])
        elo=davidson(self.ratings[home],self.ratings[away],self.cfg['elo'])
        goals=score_model(*self.rates(home,away),max_goals=self.cfg['poisson']['max_goals'])
        mix=ensemble([elo,goals],[0.5,0.5])
        return {name:dict(zip(LABELS,p)) for name,p in zip(MODELS,[(1/3,)*3,freq,elo,goals,mix])}

def distance(p,q):
    return sum(abs(p[k]-q[k]) for k in LABELS)/2

def forecast(matches, protocol):
    if tuple(protocol['labels'])!=LABELS:
        raise ValueError('invalid outcome keys')
    start,hold,end,score_day=(date.fromisoformat(protocol[k]) for k in ('warmup_start','holdout_start','holdout_end','score_cutoff'))
    if not start<hold<=end<score_day:
        raise ValueError('invalid partitions')
    cohort=[m for m in validate(matches) if start<=m.day<=end]
    rows=[]
    for day,fixtures in groupby((m for m in cohort if m.day>=hold),key=lambda m:m.day):
        history=history_on(cohort,day)
        state=TeamState(history,protocol['models'])
        digest=sha(canonical([[m.key,v.eligible.isoformat(),v.goals] for m,v in history]))
        for m in fixtures:
            predictions=state.predict(m.home,m.away)
            tv=distance(predictions['elo'],predictions['poisson'])
            retained=tv<=protocol['gate']['primary']
            body=dict(id=m.key,cutoff=day.isoformat(),home=m.home,away=m.away,
                      clock='reconstructed-next-calendar-day',training_n=len(history),training_sha256=digest,
                      probabilities=predictions,total_variation=tv,gate='ISSUED' if retained else 'ABSTAINED')
            issue_hash=sha(canonical(body))
            actual=m.score_as_of(score_day)
            receipt=dict(**body,forecast_sha256=issue_hash,truth=outcome(actual.goals) if actual else None,
                         ft=list(actual.goals) if actual else None,
                         scored_revision_eligible=actual.eligible.isoformat() if actual else None)
            rows.append(dict(**receipt,receipt_sha256=sha(canonical(receipt))))
    return rows
