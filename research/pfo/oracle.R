options(digits=17, warn=1)
cases <- read.csv(file("stdin"), header=FALSE)
for (i in seq_len(nrow(cases))) {
  h <- cases[i,1]; a <- cases[i,2]; rho <- cases[i,3]; k <- 0:40
  m <- outer(dpois(k,h),dpois(k,a))
  m[1,1] <- m[1,1]*(1-h*a*rho); m[1,2] <- m[1,2]*(1+h*rho)
  m[2,1] <- m[2,1]*(1+a*rho); m[2,2] <- m[2,2]*(1-rho)
  cat(sprintf("%.17g,%.17g,%.17g\n",sum(m[lower.tri(m)]),sum(diag(m)),sum(m[upper.tri(m)])))
}
