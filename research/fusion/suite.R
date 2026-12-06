source("math.R")
x<-scan("x.txt",quiet=TRUE); yy<-scan("y.txt",quiet=TRUE)
s<-1729;nh<-0
for(i in 1:4096){s<-(s*16807)%%2147483647;nh<-nh+as.integer(8*s<=3*2147483647)}
q<-3/8
opt<-optimize(function(v) q*(1-v)^2+(1-q)*v^2,c(0,1))
t<-0:4;response<-2*exp(t/4)
model<-nls(response~a*exp(k*t),start=list(a=1,k=.1),control=nls.control(scaleOffset=1e-10))
z<-x+1e9
v<-c(n=length(x),mean=mean(x),var_sample=var(x),var_pop=mean((x-mean(x))^2),sd_sample=sd(x),sd_pop=sqrt(mean((x-mean(x))^2)),
     cov_sample=cov(x,yy),correlation=cor(x,yy),slope=unname(coef(lm(yy~x))[2]),binom_p2=dbinom(2,4,.25),
     beta_mean=6/13,entropy_nats=-sum(c(.5,.5)*log(c(.5,.5))),optimal_p=opt$minimum,mc_hits=nh,
     raw_var=mean(z^2)-mean(z)^2,centered_var=mean((z-mean(z))^2),amplitude=unname(coef(model)[1]),rate=unname(coef(model)[2]),
     beta_var=integrate(function(v)(v-6/13)^2*dbeta(v,6,7),0,1)$value,logloss=-mean(log(ifelse(d$y,d$p,1-d$p))))
for(k in names(v))cat(sprintf("METRIC %s %.17g\n",k,v[[k]]))
