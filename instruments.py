"""Pure-Python reference instruments. Discrete probabilities use unit scale."""
import math
import random

def finite(x):
    if isinstance(x, bool) or not isinstance(x, (int,float)) or not math.isfinite(x):
        raise ValueError('finite real number required')
    return x

def positive(x):
    if finite(x) <= 0:
        raise ValueError('positive value required')
    return x

def unit(p):
    if not 0 <= finite(p) <= 1:
        raise ValueError('probability outside [0,1]')
    return p

def vector(p):
    if not p or not math.isclose(sum(map(unit,p)),1.0,rel_tol=0,abs_tol=1e-12):
        raise ValueError('normalized vector required')
    return tuple(p)

def count(k):
    if type(k) is not int or k < 0:
        raise ValueError('nonnegative integer count required')
    return k

def bayes(prior, likelihood, other_likelihood):
    a = unit(prior)*unit(likelihood)
    return a / positive(a + (1-prior)*unit(other_likelihood))

def conditional(joint, marginal):
    if unit(joint) > unit(marginal):
        raise ValueError('joint exceeds marginal')
    return joint / positive(marginal)

def poisson(k, rate):
    count(k)
    if finite(rate) < 0:
        raise ValueError('negative rate')
    if rate == 0:
        return float(k==0)
    return math.exp(-rate + k*math.log(rate) - math.lgamma(k+1))

def score_model(home_rate, away_rate, rho=0.0, max_goals=16):
    finite(rho)
    if not 1 <= count(max_goals) <= 100:
        raise ValueError('unsupported grid')
    hp = [poisson(k,home_rate) for k in range(max_goals+1)]
    ap = [poisson(k,away_rate) for k in range(max_goals+1)]
    adjustments = {(0,0):1-home_rate*away_rate*rho,(0,1):1+home_rate*rho,
                   (1,0):1+away_rate*rho,(1,1):1-rho}
    if min(adjustments.values()) < 0:
        raise ValueError('invalid Dixon-Coles correction')
    sums = [0.0]*3
    for h,ph in enumerate(hp):
        for a,pa in enumerate(ap):
            sums[0 if h>a else 2 if h<a else 1] += ph*pa*adjustments.get((h,a),1)
    mass = sum(sums)
    if abs(1-mass) > 1e-8:
        raise ValueError('excess probability outside grid')
    return vector([p/mass for p in sums])

def elo_expected(rating, opponent):
    diff = (finite(rating)-finite(opponent))*math.log(10)/400
    return 1/(1+math.exp(-diff)) if diff >= 0 else math.exp(diff)/(1+math.exp(diff))

def elo_update(rating, opponent, score, k=20):
    change = positive(k)*(unit(score)-elo_expected(rating,opponent))
    return rating+change, opponent-change

def monte_carlo(p, trials, seed):
    p = vector(p)
    if not 1 <= count(trials) <= 1_000_000:
        raise ValueError('trial budget exceeded')
    rng = random.Random(seed)
    hits = [0]*len(p)
    for index in rng.choices(range(len(p)), weights=p, k=trials):
        hits[index] += 1
    return tuple(x/trials for x in hits)

def linear_fit(xs, ys):
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError('paired samples required')
    xbar,ybar = sum(map(finite,xs))/len(xs),sum(map(finite,ys))/len(ys)
    slope = sum((x-xbar)*(y-ybar) for x,y in zip(xs,ys))/positive(sum((x-xbar)**2 for x in xs))
    return ybar-slope*xbar, slope

def entropy(p):
    return -sum(x*math.log2(x) for x in vector(p) if x)

def scores(p, truth):
    p = vector(p)
    if type(truth) is not int or not 0 <= truth < len(p):
        raise ValueError('unknown outcome')
    return sum((x-float(i==truth))**2 for i,x in enumerate(p)), -math.log(p[truth]) if p[truth] else math.inf

def odds_market(decimal_odds):
    if not decimal_odds or any(finite(x)<=1 for x in decimal_odds):
        raise ValueError('decimal odds must exceed one')
    raw = [1/x for x in decimal_odds]
    total = sum(raw)
    return tuple(x/total for x in raw), total-1

def ensemble(vectors, weights):
    weights = vector(weights)
    if len(vectors) != len(weights):
        raise ValueError('one weight per vector')
    vs = [vector(v) for v in vectors]
    if len({len(v) for v in vs}) != 1:
        raise ValueError('outcome dimensions differ')
    return vector([sum(w*x for w,x in zip(weights,col)) for col in zip(*vs)])

def calibration(pairs, bins=5):
    if not pairs or not 1 <= count(bins) <= 100:
        raise ValueError('observations and bins required')
    cells = [[] for _ in range(bins)]
    for p,y in pairs:
        if type(y) is not int or y not in (0,1):
            raise ValueError('binary observation required')
        cells[min(bins-1,int(unit(p)*bins))].append((p,y))
    result = []
    for i,c in enumerate(cells):
        if c:
            n=len(c)
            result.append(dict(bin=i,n=n,mean_p=sum(p for p,_ in c)/n, frequency=sum(y for _,y in c)/n))
    return result, sum(c['n']*abs(c['mean_p']-c['frequency']) for c in result)/len(pairs)

def wilson(successes, n, z=1.959963984540054):
    if count(successes) > count(n) or not n:
        raise ValueError('invalid binomial counts')
    positive(z)
    p=successes/n
    scale=1+z*z/n
    center=(p+z*z/(2*n))/scale
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/scale
    return max(0,center-half), min(1,center+half)
