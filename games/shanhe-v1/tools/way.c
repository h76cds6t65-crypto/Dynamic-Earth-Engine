// 每一條路：從一縣的城到另一縣的城，挑最省力的走法。由 tools/way.py 編譯和呼叫：讀 in.bin，寫 out.bin。
// 一格約 3.7 公里，往十六個方向走。省不省力看坡度、崎嶇、海拔、要不要過大河；走在已經有路的地方省兩成，所以路會自己併成幹線。
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float k;int i;}Q; static Q*q; static int qn,qm;
static void push(float k,int i){ if(qn==qm){qm=qm*2+1024;q=realloc(q,sizeof(Q)*qm);} int c=qn++; while(c){int p=(c-1)/2; if(q[p].k<k||(q[p].k==k&&q[p].i<=i))break; q[c]=q[p]; c=p;} q[c].k=k;q[c].i=i; }
static Q pop(){ Q r=q[0],l=q[--qn]; int c=0; for(;;){int d=2*c+1; if(d>=qn)break; if(d+1<qn&&(q[d+1].k<q[d].k||(q[d+1].k==q[d].k&&q[d+1].i<q[d].i)))d++; if(l.k<q[d].k||(l.k==q[d].k&&l.i<=q[d].i))break; q[c]=q[d]; c=d;} q[c]=l; return r; }
static int W,H,N; static float *h,*rel,*kx,*wob,ky; static unsigned char *land,*riv,*used;
static const int DX[16]={1,-1,0,0,1,1,-1,-1,2,2,-2,-2,1,1,-1,-1},DY[16]={0,0,1,-1,1,-1,1,-1,1,-1,1,-1,2,-2,2,-2}; static const float RC[5]={0,2,6,20,45};
#define WMIN .62f
static float slope(int a,int b,float d){ return fabsf(h[a]-h[b])/d; }                       // 一公里高幾公尺
static float face(int b,float s,int road){ if(!land[b]) return 12.f; float f=1+fminf(60.f,(s/14)*(s/14))+fmaxf(0,rel[b]-15)/45+fmaxf(0,h[b]-3000)/800; f*=wob[b]; if(riv[b])f*=1.35f; return road&&used[b]?f*.8f:f; }
int main(int c,char**v){
  FILE*f=fopen(v[1],"rb"); int hd[3]; if(fread(hd,4,3,f)!=3)return 1; W=hd[0];H=hd[1]; int n=hd[2]; N=W*H; h=malloc(4*N);rel=malloc(4*N);wob=malloc(4*N);land=malloc(N);riv=malloc(N);kx=malloc(4*H); int*E=malloc(16*n);
  if(!fread(&ky,4,1,f)||!fread(kx,4,H,f)||!fread(h,4,N,f)||!fread(rel,4,N,f)||!fread(wob,4,N,f)||!fread(land,1,N,f)||!fread(riv,1,N,f)||!fread(E,16,n,f))return 1; fclose(f);
  used=calloc(N,1); float*D=malloc(4*N); int*P=malloc(4*N); for(int i=0;i<N;i++)D[i]=1e30f; int*T=malloc(4*N),tn=0; f=fopen(v[2],"wb");
  for(int e=0;e<n;e++){ int x0=E[e*4],y0=E[e*4+1],x1=E[e*4+2],y1=E[e*4+3]; int L=abs(x1-x0)+abs(y1-y0),m=50+L*7/10; int ax=x0<x1?x0-m:x1-m,bx=x0>x1?x0+m:x1+m,ay=y0<y1?y0-m:y1-m,by=y0>y1?y0+m:y1+m; if(ax<0)ax=0;if(ay<0)ay=0;if(bx>=W)bx=W-1;if(by>=H)by=H-1;
    int s=y0*W+x0,g=y1*W+x1; qn=0;tn=0; D[s]=0;P[s]=-1;T[tn++]=s;push(0,s);
    while(qn){ Q a=pop(); int i=a.i,x=i%W,y=i/W; float hx=(x-x1)*kx[y],hy=(y-y1)*ky; if(a.k>D[i]+WMIN*sqrtf(hx*hx+hy*hy)+1e-2f*(1+D[i]*1e-3f)) continue; if(i==g)break;
      for(int k=0;k<16;k++){ int X=x+DX[k],Y=y+DY[k]; if(X<ax||X>bx||Y<ay||Y>by)continue; int j=Y*W+X; float dx=DX[k]*kx[y],dy=DY[k]*ky,d=sqrtf(dx*dx+dy*dy),co;
        if(k<8){ co=d*face(j,slope(i,j,d),1); if(riv[j]&&!riv[i])co+=RC[riv[j]]*(used[j]&&used[i]?.6f:1); }
        else { int o,p; if(k<12){o=y*W+x+DX[k]/2;p=(y+DY[k])*W+x+DX[k]/2;}else{o=(y+DY[k]/2)*W+x;p=(y+DY[k]/2)*W+x+DX[k];} float hm=(h[o]+h[p])/2,s1=fabsf(hm-h[i])/(d/2),s2=fabsf(hm-h[j])/(d/2); int r=riv[o]>riv[p]?riv[o]:riv[p]; int b=land[o]?o:p; if(!land[o]||!land[p])b=land[o]?p:o; co=d/2*(face(b,s1,0)+face(j,s2,1)); if((r||riv[j])&&!riv[i])co+=RC[r>riv[j]?r:riv[j]]; }
        float z=D[i]+co; if(z<D[j]){ if(D[j]>1e29f)T[tn++]=j; D[j]=z;P[j]=i; float ux=(X-x1)*kx[Y],uy=(Y-y1)*ky; push(z+WMIN*sqrtf(ux*ux+uy*uy),j);} } }
    int m2=0; for(int i=g;i>=0;i=P[i])m2++; int*o=malloc(4*m2),k=m2; for(int i=g;i>=0;i=P[i])o[--k]=i; float cst=D[g]; fwrite(&m2,4,1,f);fwrite(&cst,4,1,f);fwrite(o,4,m2,f); for(int i=0;i<m2;i++)used[o[i]]=1; free(o); for(int i=0;i<tn;i++)D[T[i]]=1e30f; }
  fclose(f); return 0; }
