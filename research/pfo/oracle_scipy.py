import math
import sys
from scipy.stats import skellam

for line in sys.stdin:
    h,a,rho=map(float,line.split(","))
    dx=math.exp(-h-a)*h*a*rho
    print(skellam.sf(0,h,a)+dx,skellam.pmf(0,h,a)-2*dx,skellam.cdf(-1,h,a)+dx,sep=",")
