#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <vector>
#include <string>
#include <cassert>
#include <iomanip>
using namespace std;
constexpr int N=2000, M=N*N, B=8, L=10;
constexpr double PI=3.14159265358979;
double sat(double v){return clamp(v,0.,1.);}
struct Cell {double v=0,m=0,cap=0,gap=0;};
struct Tuft {
 Cell q[B][L]; double flux[B][L]={},initial=0,added=0,out=0,pig=0,splay=0,vel[2]={},lag[2]={};
 bool feed=true;
 void geometry(double p) {
  for(int b=0;b<B;b++)for(int j=0;j<L;j++){
   double u=(j+.5)/L,z=abs((b+.5)*2/B-1),R=.36+.64*sin(u*PI*.62);
   double f=p*pow(1-u,1.6),a=R*(1+.82*f),h=R*(1-.55*f);
   double A=PI*a*h,solid=.42*PI*R*R;
   auto& t=q[b][j];
   t.cap=(A-solid)*(1-.38*z*z)*1130000/(B*L);
   t.gap=sqrt((A-solid)/solid);
  }
 }
 Tuft(){geometry(0);for(auto& lane:q)for(auto& t:lane){t.v=t.cap;t.m=t.v*.84;initial+=t.v;}}
 void advance(double ms,double p,double vx,double vy,bool lift){
  int n=max(1,int(ceil(ms/2)));double dt=ms/n;
  for(int k=0;k<n;k++){
   splay+=(p-splay)*(1-exp(-dt/(lift?48.:24.)));
   geometry(splay);
   for(int d=0;d<2;d++){
    double dv=((d?vy:vx)-vel[d])*(1-exp(-dt/23));
    lag[d]=clamp(lag[d]*exp(-dt/42)-.115*dv,-.38,.38);vel[d]+=dv;
   }
   for(int b=0;b<B;b++){
    for(int j=0;j<L-1;j++){
     auto& a=q[b][j];auto& c=q[b][j+1];
     auto pressure=[](const Cell& t){double s=t.v/t.cap;return -(1-min(1.,s))/t.gap+3*max(0.,s-1);};
     double r=min(a.gap,c.gap),speed=.029*r*r*min(a.cap,c.cap)*(pressure(c)-pressure(a));
     double& flow=flux[b][j];flow+=(speed-flow)*(1-exp(-dt/9));
     auto& from=flow>=0?c:a;auto& to=flow>=0?a:c;
     double dv=min({abs(flow)*dt,from.v,max(0.,to.cap-to.v)});
     double dm=dv*from.m/max(1e-14,from.v);
     from.v-=dv;from.m-=dm;to.v+=dv;to.m+=dm;
    }
    auto& root=q[b][L-1];if(feed){double dv=max(0.,root.cap-root.v);added+=dv;root.v+=dv;root.m+=dv*.84;}
   }
  }
 }
 pair<double,double> draw(int b,int j,double demand){
  auto& a=q[b][j];double v=min(a.v,demand*sqrt(clamp(a.v/a.cap,0.,1.2)));
  double m=min(a.m,v*a.m/max(a.v,1e-9)*.977);
  a.v-=v;a.m-=m;out+=v;pig+=m;return {v,m};
 }
 double fill(int j){double v=0,c=0;for(auto& row:q){v+=row[j].v;c+=row[j].cap;}return v/c;}
 void check(){double w=0,m=0;for(auto& row:q)for(auto& t:row){assert(t.v>=-1e-8&&t.m>=-1e-8);w+=t.v;m+=t.m;}
  assert(abs(w+out-initial-added)<1e-5);assert(abs(m+pig-.84*(initial+added))<1e-5);}
};
float grain[M],tip[96*96],water[M],ink[M],fixedInk[M],coverage[M],dw[M],dm[M];
bool listed[M];vector<int> active;
bool sharp=false;double evap=0;
void touch(int i){if(!listed[i]){listed[i]=true;active.push_back(i);}}
void tick(double dt){
 size_t n=active.size();
 for(size_t j=0;j<n;j++){
  int i=active[j];if(water[i]<.001)continue;
  for(int k:{i-1,i+1,i-N,i+N}){
   if(k<0||k>=M||abs(i%N-k%N)>1)continue;
   double d=water[i]-water[k];if(d<=0)continue;
   double f=min(.16,dt*.006)*(grain[k]*.75+.55);
   if(sharp){
    f*=.35;
    if(water[k]<.06)f*=.015+.14*sat((grain[k]-.57)*5.);
   } else if(water[k]<.015)f*=.28;
   double dv=f*d,dc=dv*ink[i]/water[i];
   dw[i]-=dv;dw[k]+=dv;dm[i]-=dc;dm[k]+=dc;touch(k);
   if(water[k]>.02){
    double dc2=min(.072,dt*.0035)*min(water[i],water[k])*max(0.f,ink[i]/water[i]-ink[k]/water[k]);
    dm[i]-=dc2;dm[k]+=dc2;
   }
  }
 }
 for(int i:active){
  water[i]+=dw[i];ink[i]+=dm[i];dw[i]=dm[i]=0;
  assert(water[i]>-1e-5&&ink[i]>-1e-5);
  double lost=min(double(water[i]),dt*(.000033+.00025*water[i]));
  water[i]-=lost;evap+=lost;
  double fix=water[i]<.004?ink[i]:ink[i]*(1-exp(-dt*.00048*(.55+grain[i])));
  ink[i]-=fix;fixedInk[i]+=fix;
 }
}
struct P {double s,x,y,p,t,tx,ty;};
double sample(double u,double v){
 if(u*u+v*v>=1)return 0;
 double x=clamp(47.5+48*u,0.,94.999),y=clamp(47.5+48*v,0.,94.999);
 int a=int(x),b=int(y),k=b*96+a;x-=a;y-=b;
 return (1-y)*((1-x)*tip[k]+x*tip[k+1])+y*((1-x)*tip[k+96]+x*tip[k+97]);
}
int main(int argc,char** argv){
 string name=argv[1];sharp=(name=="wick"||name=="drydown");bool settle=name=="layered"||name=="drydown",fixed=name=="uniform";
 Tuft brush;brush.feed=name!="sealed";
 ifstream("paper.bin",ios::binary).read((char*)grain,sizeof grain);
 ifstream("bristle.bin",ios::binary).read((char*)tip,sizeof tip);
 ifstream in("path.txt");ofstream log(name+"_profile.csv");log<<"time,path,spread,tip,neck,belly,root,water_out,pigment_out,base_feed\n";
 P a={},b;double clock=0,waterOut=0,pigOut=0;int count=0;
 while(in>>b.s>>b.x>>b.y>>b.p>>b.t>>b.tx>>b.ty){
  bool down=!count||b.s!=a.s;
  if(down){fill(coverage,coverage+M,0);
   if(settle)for(int i:active){fixedInk[i]+=ink[i];ink[i]=0;evap+=water[i];water[i]=0;}
   brush.advance(b.t-a.t,0,0,0,true);a=b;
  }
  int steps=max(1,int(ceil(hypot(b.x-a.x,b.y-a.y)/1.9)));
  for(int h=1;h<=steps;h++){
   double f=double(h)/steps,dt=(b.t-a.t)/steps,tm=a.t+(b.t-a.t)*f;
   while(clock+15<=tm){tick(15);clock+=15;}
   double p=a.p+(b.p-a.p)*f,x=a.x+(b.x-a.x)*f,y=a.y+(b.y-a.y)*f;
   double den=max(1.,b.t-a.t);brush.advance(dt,p,(b.x-a.x)/den,(b.y-a.y)/den,false);
   double r=max(.5,60.765*p),ang=atan2(b.ty,b.tx),cs=cos(ang),sn=sin(ang);
   for(int yy=max(0,int(y-r));yy<=min(N-1,int(y+r));yy++)for(int xx=max(0,int(x-r));xx<=min(N-1,int(x+r));xx++){
    int i=yy*N+xx;double dx=(xx+.5-x)/r,dy=(yy+.5-y)/r,u=dx*cs+dy*sn,v=dy*cs-dx*sn;
    double mask=sample(u,v);if(mask<=0)continue;
    double da=mask*(1-coverage[i]);coverage[i]+=da;
    if(da<1e-7)continue;
    int bundle=clamp(int((v+1)*B*.5),0,B-1),level=clamp(int((u+1)*.5*(1+3.8*brush.splay)),0,L-1);
    double squeeze=clamp(1.+.7*(p-brush.splay)+brush.lag[0]*dx+brush.lag[1]*dy,.48,1.48);
    double demand=da*(.97+.20*(grain[i]-.5))*(fixed?1.:squeeze);
    // An already saturated sheet draws less. Return a fraction of bound colour to suspension.
    if(name=="meld" || sharp){
      double wet=sat(water[i]/.76);
      demand*=1.-.88*wet;
      double lift=fixedInk[i]*da*wet*.63;
      fixedInk[i]-=lift;ink[i]+=lift;
    }
    auto [w,m]=fixed?make_pair(demand,.84*demand):brush.draw(bundle,level,demand);
    waterOut+=w;pigOut+=m;touch(i);water[i]+=w;
    double bound=sharp?(.13+.27*grain[i])*(1.-.75*sat(water[i]-w)):0.;
    fixedInk[i]+=bound*m;ink[i]+=(1.-bound)*m;
   }
  }
  brush.check();
  log<<b.t<<","<<b.s<<","<<brush.splay<<","<<brush.fill(0)<<","<<brush.fill(2)<<","<<brush.fill(5)<<","<<brush.fill(9)<<","<<waterOut<<","<<pigOut<<","<<brush.added<<"\n";
  count++;a=b;
 }
 assert(count==906);
 for(int t=0;t<160;t++)tick(15);
 double mw=0,mp=0;
 for(int i:active){mw+=water[i];mp+=fixedInk[i]+ink[i];fixedInk[i]+=ink[i];}
 cerr<<setprecision(10)<<name<<" water "<<waterOut<<" pigment "<<pigOut<<" evaporated "<<evap<<" discrepancies "<<mw+evap-waterOut<<" "<<mp-pigOut<<"\n";
 assert(abs(mw+evap-waterOut)<1e-5*waterOut&&abs(mp-pigOut)<1e-5*pigOut);
 ofstream(name+".f32",ios::binary).write((char*)fixedInk,sizeof fixedInk);
}
