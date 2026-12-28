// cut_count.c (r42): what a list of cut boxes, applied one after another in a given order, leaves of a mesh's vertices and
// faces -- as NCWE Studio's export cuts it: a triangle that is not wholly beyond one of a box's faces is split along the
// box's faces across its depth, its height, its width; the pieces outside stay (each a fan), what is left inside goes; the two
// triangles of an edge share the new vertex on it. Checked against Studio's own count (api.meshedit.select, the hull's
// main part, r42's 384 boxes in the order they were made): 65,399 vertices and 48,621 faces here, 65,695 and 48,732 there.
// Built and used by cut_order.py beside it.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <float.h>
typedef struct { double c[3], R[9], h[3], lo[3], hi[3]; } Op;
static double *V; static int nv0; static int *T0; static int nt0; static double *TB0; // tri boxes
typedef struct { int i; double q[3]; } Pt;
static int maxv, maxt;
static double *W; static int *T; static double *TB; static char *AL; static int *mark; static int stampv=0;
static int nv, nt;
#define HS 65536
typedef struct { long long key; int idx; double q[3]; int st; } EH;
static EH *eh; static int ehst=0;
// simple uniform grid over xz for triangles lookup is skipped: linear scan with boxes (32k..60k) is fine but slow; use coarse buckets
static int *cellHead,*cellNext,*cellTri; static int ncell; static int GX=64,GZ=64; static double gx0,gz0,gsx,gsz;
static int cellCap;
static int *triSeen; static int seenStamp=0;
static void addTri(int t){ // to the grid
  int x0=(int)((TB[6*t+0]-gx0)/gsx),x1=(int)((TB[6*t+3]-gx0)/gsx),z0=(int)((TB[6*t+2]-gz0)/gsz),z1=(int)((TB[6*t+5]-gz0)/gsz);
  if(x0<0)x0=0; if(z0<0)z0=0; if(x1>=GX)x1=GX-1; if(z1>=GZ)z1=GZ-1;
  for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++){ if(ncell>=cellCap){fprintf(stderr,"cells\n");exit(1);} cellTri[ncell]=t; cellNext[ncell]=cellHead[x*GZ+z]; cellHead[x*GZ+z]=ncell++; }
}
void setup(double *v,int n,int *t,int m){
  V=v;nv0=n;T0=t;nt0=m; maxv=n+200000; maxt=m+400000; W=malloc(maxv*24); T=malloc(maxt*12); TB=malloc(maxt*48); AL=malloc(maxt); mark=calloc(maxv,4); eh=calloc(HS,sizeof(EH));
  TB0=malloc(m*48); cellCap=maxt*6; cellHead=malloc(GX*GZ*4); cellNext=malloc(cellCap*4); cellTri=malloc(cellCap*4); triSeen=calloc(maxt,4);
  double a[3]={1e18,1e18,1e18},b[3]={-1e18,-1e18,-1e18};
  for(int i=0;i<m;i++)for(int k=0;k<3;k++){double lo=1e18,hi=-1e18;for(int j=0;j<3;j++){double x=v[3*t[3*i+j]+k];if(x<lo)lo=x;if(x>hi)hi=x;}TB0[6*i+k]=lo;TB0[6*i+3+k]=hi;if(lo<a[k])a[k]=lo;if(hi>b[k])b[k]=hi;}
  gx0=a[0];gz0=a[2];gsx=(b[0]-a[0])/GX+1e-9;gsz=(b[2]-a[2])/GZ+1e-9;
}
static Pt cut_edge(Pt*p,Pt*q,double dp,double dq,int plane){
  int a=p->i<q->i?p->i:q->i,b=p->i<q->i?q->i:p->i; long long key=(((long long)a*1000003LL+b)*7+plane); unsigned h=(unsigned)((unsigned long long)key*11400714819323198485ULL>>48)%HS;
  while(eh[h].st==ehst){ if(eh[h].key==key){Pt r;r.i=eh[h].idx;memcpy(r.q,eh[h].q,24);return r;} h=(h+1)%HS; }
  double f=dp/(dp-dq); Pt r; for(int k=0;k<3;k++){W[3*nv+k]=W[3*p->i+k]*(1-f)+W[3*q->i+k]*f; r.q[k]=p->q[k]*(1-f)+q->q[k]*f;} r.i=nv++; if(nv>=maxv){fprintf(stderr,"verts\n");exit(1);}
  eh[h].st=ehst;eh[h].key=key;eh[h].idx=r.i;memcpy(eh[h].q,r.q,24);return r;
}
// ops: n x (c3,R9,h3) ; order: indices; out: verts, faces. perop (or NULL): vertices used after? (made by each op)
int run(double *ops,int *order,int n,int *out,int *made){
  const double eps=1e-5; static int cand[400000];
  memcpy(W,V,nv0*24); memcpy(T,T0,nt0*12); memcpy(TB,TB0,nt0*48); nv=nv0; nt=nt0; memset(AL,1,nt0);
  for(int i=0;i<GX*GZ;i++)cellHead[i]=-1; ncell=0; for(int i=0;i<nt0;i++)addTri(i);
  static const int ax_[6]={2,2,1,1,0,0}; static const double sg_[6]={1,-1,1,-1,1,-1};
  for(int o=0;o<n;o++){
    double*O=ops+15*order[o]; double*c=O,*R=O+3,*h=O+12; double lo[3],hi[3];
    for(int k=0;k<3;k++){double e=fabs(R[3*k])*h[0]+fabs(R[3*k+1])*h[1]+fabs(R[3*k+2])*h[2];lo[k]=c[k]-e-eps;hi[k]=c[k]+e+eps;}
    int nc=0; seenStamp++; int nt1=nt; int nv1=nv;
    int x0=(int)((lo[0]-gx0)/gsx),x1=(int)((hi[0]-gx0)/gsx),z0=(int)((lo[2]-gz0)/gsz),z1=(int)((hi[2]-gz0)/gsz); if(x0<0)x0=0;if(z0<0)z0=0;if(x1>=GX)x1=GX-1;if(z1>=GZ)z1=GZ-1;
    for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++)for(int e=cellHead[x*GZ+z];e>=0;e=cellNext[e]){int t=cellTri[e]; if(!AL[t]||triSeen[t]==seenStamp)continue; triSeen[t]=seenStamp;
      if(TB[6*t]<hi[0]&&TB[6*t+1]<hi[1]&&TB[6*t+2]<hi[2]&&TB[6*t+3]>lo[0]&&TB[6*t+4]>lo[1]&&TB[6*t+5]>lo[2])cand[nc++]=t;}
    ehst++;
    for(int j=0;j<nc;j++){int t=cand[j]; Pt cur[16];int m=3;int rej=0;
      for(int k=0;k<3;k++){cur[k].i=T[3*t+k];double d[3];for(int a=0;a<3;a++)d[a]=W[3*cur[k].i+a]-c[a];for(int a=0;a<3;a++)cur[k].q[a]=d[0]*R[a]+d[1]*R[3+a]+d[2]*R[6+a];}
      for(int a=0;a<3&&!rej;a++){ if(cur[0].q[a]>=h[a]-eps&&cur[1].q[a]>=h[a]-eps&&cur[2].q[a]>=h[a]-eps)rej=1; if(cur[0].q[a]<=-h[a]+eps&&cur[1].q[a]<=-h[a]+eps&&cur[2].q[a]<=-h[a]+eps)rej=1; }
      if(rej)continue;
      Pt outp[6][16];int om[6];int no=0;
      for(int p=0;p<6&&m>=3;p++){int a=ax_[p];double s=sg_[p];double d[16];int allin=1,allout=1;for(int k=0;k<m;k++){d[k]=s*cur[k].q[a]-h[a];if(d[k]>eps)allin=0;if(d[k]<-eps)allout=0;}
        if(allin)continue; if(allout){memcpy(outp[no],cur,sizeof(Pt)*m);om[no++]=m;m=0;break;}
        Pt A[16],B[16];int na=0,nb=0;for(int k=0;k<m;k++){Pt*P=&cur[k],*Q=&cur[(k+1)%m];double dp=d[k],dq=d[(k+1)%m]; if(dp>=-eps&&dp<=eps){A[na++]=*P;B[nb++]=*P;}else if(dp>0)A[na++]=*P;else B[nb++]=*P;
          if((dp>eps&&dq<-eps)||(dp<-eps&&dq>eps)){Pt x=cut_edge(P,Q,dp,dq,p);A[na++]=x;B[nb++]=x;}}
        if(na>=3){memcpy(outp[no],A,sizeof(Pt)*na);om[no++]=na;} memcpy(cur,B,sizeof(Pt)*nb);m=nb;}
      if(m<3&&no==1&&om[0]==3&&outp[0][0].i<nv1&&outp[0][1].i<nv1&&outp[0][2].i<nv1)continue; // untouched
      AL[t]=0;
      for(int q=0;q<no;q++)for(int k=1;k+1<om[q];k++){int a=outp[q][0].i,b=outp[q][k].i,e=outp[q][k+1].i; if(nt>=maxt){fprintf(stderr,"tris\n");exit(1);} T[3*nt]=a;T[3*nt+1]=b;T[3*nt+2]=e;
        for(int g=0;g<3;g++){double x=W[3*a+g],y=W[3*b+g],z=W[3*e+g];double l=x<y?x:y;if(z<l)l=z;double H=x>y?x:y;if(z>H)H=z;TB[6*nt+g]=l;TB[6*nt+3+g]=H;} AL[nt]=1;triSeen[nt]=0;nt++; addTri(nt-1);}
    }
    if(made)made[order[o]]=nv-nv1;
  }
  stampv++; int used=0,f=0; for(int t=0;t<nt;t++)if(AL[t]){f++;for(int k=0;k<3;k++){int i=T[3*t+k];if(mark[i]!=stampv){mark[i]=stampv;used++;}}}
  out[0]=used;out[1]=f;return used;
}
int tris(double*o){int n=0;for(int t=0;t<nt;t++)if(AL[t]){for(int k=0;k<3;k++)memcpy(o+9*n+3*k,W+3*T[3*t+k],24);n++;}return n;}
