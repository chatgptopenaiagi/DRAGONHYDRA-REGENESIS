from pathlib import Path
import csv,json,sys
def main():
    mode=sys.argv[1]
    with Path("fixture.csv").open() as f:rows=list(csv.DictReader(f))
    if mode=="scipy":
        import scipy
        from scipy.stats import linregress
        p=[float(r["p"]) for r in rows];y=[int(r["y"]) for r in rows]
        print(json.dumps(dict(version=scipy.__version__,brier=sum((v-t)**2 for v,t in zip(p,y))/len(y),ols_slope=linregress(p,y).slope)))
    elif mode=="sympy":
        import sympy as sp
        a=[sp.Rational(r["p"]) for r in rows];b=[sp.Integer(r["y"]) for r in rows]
        x,q=sp.symbols("x q");deriv=sp.simplify(sp.diff(q*(1-x)**2+(1-q)*x**2,x)-2*(x-q));assert deriv==0
        av=sum(a)/len(a);bv=sum(b)/len(b);m=sum((v-av)*(t-bv) for v,t in zip(a,b))/sum((v-av)**2 for v in a)
        loss=sum((v-t)**2 for v,t in zip(a,b))/len(a);print(json.dumps(dict(version=sp.__version__,brier=float(loss),ols_slope=float(m),exact=[str(loss),str(m)],identity=str(deriv),symbolic=[str(deriv),str(sp.diff(q*(1-x)**2+(1-q)*x**2,x,2)),str(sp.integrate((x-q)**2,(x,0,1),(q,0,1)))])))
    else:raise ValueError("unknown mode")
if __name__=="__main__":main()
