#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef float f;static int W,H,N;typedef struct{f k;int i;}Q;static Q*q;static int qn;
static void push(f k,int i){int c=qn++;while(c){int p=(c-1)/2;if(q[p].k<=k)break;q[c]=q[p];c=p;}q[c].k=k;q[c].i=i;}
static Q pop(){Q r=q[0],l=q[--qn];int c=0;for(;;){int d=2*c+1;if(d>=qn)break;if(d+1<qn&&q[d+1].k<q[d].k)d++;if(q[d].k>=l.k)break;q[c]=q[d];c=d;}q[c]=l;return r;}
static unsigned hs(unsigned a,unsigned b){a=a*374761393u+b*668265263u;a=(a^(a>>13))*1274126177u;return a^(a>>16);}
int main(int c,char**v){W=atoi(v[1]);H=atoi(v[2]);int it=atoi(v[3]);f K=atof(v[4]);N=W*H;q=malloc(sizeof(Q)*N*2);f*h=malloc(4*N),*A=malloc(4*N),*F=malloc(4*N),*t=malloc(4*N);int*r=malloc(4*N),*o=malloc(4*N);char*d=malloc(N);FILE*g=fopen(v[5],"rb");fread(h,4,N,g);fclose(g);
 for(int z=0;z<it;z++){memset(d,0,N);qn=0;int m=0;for(int i=0;i<N;i++){r[i]=i;int x=i%W,y=i/W;if(h[i]<=0||x==0||y==0||x==W-1||y==H-1){d[i]=1;F[i]=h[i];push(h[i],i);}}
  while(qn){Q e=pop();int i=e.i,x=i%W,y=i/W;o[m++]=i;for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){int X=x+b,Y=y+a;if(X<0||Y<0||X>=W||Y>=H)continue;int j=Y*W+X;if(d[j])continue;d[j]=1;r[j]=i;F[j]=h[j]>e.k+1e-4f?h[j]:e.k+1e-4f;push(F[j],j);}}
  for(int k=0;k<m;k++){int i=o[k],x=i%W,y=i/W;A[i]=1;if(r[i]==i)continue;f B=0;for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){int X=x+b,Y=y+a;if((!a&&!b)||X<0||Y<0||X>=W||Y>=H)continue;int j=Y*W+X;f s=(F[i]-F[j])/(a&&b?1.4142f:1)*(.55f+.9f*(hs(i,a*3+b+9)&1023)/1023.f);if(s>B){B=s;r[i]=j;}}}
  for(int k=m-1;k>=0;k--){int i=o[k];if(r[i]!=i)A[r[i]]+=A[i];}
  for(int k=0;k<m;k++){int i=o[k];if(r[i]==i)continue;f e=K*powf(A[i],.45f);f n=(h[i]+e*h[r[i]])/(1+e);if(n<h[i])h[i]=n;}
  memcpy(t,h,4*N);for(int y=1;y<H-1;y++)for(int x=1;x<W-1;x++){int i=y*W+x;if(t[i]>0)h[i]=t[i]+.2f*((t[i-1]+t[i+1]+t[i-W]+t[i+W])/4-t[i]);}}
 g=fopen(v[6],"wb");fwrite(h,4,N,g);fclose(g);}
