cases=dlmread(stdin,",");
for i=1:rows(cases)
  h=cases(i,1); a=cases(i,2); rho=cases(i,3); k=0:40;
  v=exp(-h+k.*log(h)-gammaln(k+1)); w=exp(-a+k.*log(a)-gammaln(k+1));
  g=v'*w;
  g(1,1)*=(1-h*a*rho); g(1,2)*=(1+h*rho); g(2,1)*=(1+a*rho); g(2,2)*=(1-rho);
  printf("%.17g,%.17g,%.17g\n",sum(sum(tril(g,-1))),trace(g),sum(sum(triu(g,1))));
endfor
