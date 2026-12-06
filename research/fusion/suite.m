run("math.m");
x=load("x.txt"); yy=load("y.txt");
s=1729; hits=0;
for i=1:4096
  s=mod(s*16807,2147483647);hits+=(8*s<=3*2147483647);
endfor
t=(0:4)'; target=2*exp(t/4);
[b,fval,flag]=fminsearch(@(v) sum((v(1)*exp(v(2)*t)-target).^2),[1,.1],optimset("TolX",1e-11,"TolFun",1e-17,"MaxIter",800));
assert(flag>0);
z=x+1e9; c=cov([x,yy]); a=corrcoef(x,yy); coeff=[ones(5,1),x]\yy;
o=fminbnd(@(v) 3/8*(1-v)^2+5/8*v^2,0,1);
V=[length(x),mean(x),var(x),var(x,1),std(x),std(x,1),c(1,2),a(1,2),coeff(2),nchoosek(4,2)*.25^2*.75^2,beta(7,7)/beta(6,7),-2*.5*log(.5),o,hits,mean(z.^2)-mean(z)^2,var(z,1),b(1),b(2),beta(8,7)/beta(6,7)-(beta(7,7)/beta(6,7))^2,-mean(log(y.*p+(1-y).*(1-p)))];
names=strsplit("n mean var_sample var_pop sd_sample sd_pop cov_sample correlation slope binom_p2 beta_mean entropy_nats optimal_p mc_hits raw_var centered_var amplitude rate beta_var logloss");
for i=1:length(V)
  printf("METRIC %s %.17g\n",names{i},V(i));
endfor
