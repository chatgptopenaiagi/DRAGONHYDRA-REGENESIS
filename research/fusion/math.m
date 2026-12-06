d=dlmread("fixture.csv",",",1,0);
p=d(:,1); y=d(:,2); fit=[ones(rows(p),1),p]\y;
printf("FUSION %.16g %.16g\n",mean((p-y).^2),fit(2));
