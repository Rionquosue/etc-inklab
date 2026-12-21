#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <vector>
#include <string>
#include <cassert>
#include <iomanip>
#include <memory>
#include <unordered_map>
#include <cstdint>
using namespace std;
constexpr int N=2000, M=N*N, B=8, L=10;
constexpr double PI=3.14159265358979;
double sat(double v){return clamp(v,0.,1.);}
// Parameters are read once per replay. Zeroed innovations reproduce Balanced.
struct Settings {
 double gradient=0, grainGain=1.12, wettingMs=0, diffusion=.35, pores=0, strength=1, fibre=0, wick=1;
} cfg;
struct Cell {double v=0,m=0,cap=0,gap=0;};
struct Tuft {
 Cell q[B][L]; double flux[B][L]={},initial=0,added=0,out=0,pig=0,splay=0,vel[2]={},lag[2]={};
 double initialPig=0,addedPig=0;bool feed=true;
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
 Tuft(){geometry(0);for(int b=0;b<B;b++)for(int j=0;j<L;j++){
  auto& t=q[b][j]; t.v=t.cap;
  // Pigment-rich tip from dipping. The saturated base supplies a more dilute wash.
  double load=1+cfg.gradient*(1.-1.85*j/(L-1)+.23*cos(b*2.4));
  t.m=t.v*.84*cfg.strength*load;initial+=t.v;initialPig+=t.m;
 }}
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
    auto& root=q[b][L-1];if(feed){double dv=max(0.,root.cap-root.v);added+=dv;root.v+=dv;double dm=dv*.84*cfg.strength*(1.-.85*cfg.gradient);root.m+=dm;addedPig+=dm;}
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
  assert(abs(w+out-initial-added)<1e-5);assert(abs(m+pig-initialPig-addedPig)<1e-5);}
};
// Compact per-cell coefficients, decoded once. Old replay folders remain isotropic.
struct Fibre {
 float x=1,y=1,uptake=1;
};
// Cache three fixed-point factors per cell, without retaining the input map.
struct Factors {
 uint8_t x,y,uptake;
 static uint8_t pack(float value){return uint8_t(lround(value*160));}
};
static_assert(sizeof(Factors)==3);
vector<Factors> bed;
Fibre decode(const unsigned char* bytes){
 Fibre f{0,0,0};
 for(int j:{0,2}){
  unsigned word=bytes[j]+256u*bytes[j+1];
  float x=(int(word&63)-31)*.05f,z=(int((word>>6)&31)-15)*.05f;
  float inv=1.f/(1+x*x+z*z),size=(word>>11)/31.f;
  f.x+=.5f*(.80f+.40f*x*x*inv);
  f.y+=.5f*(.80f+.40f*inv);
  f.uptake+=.5f*(.76f+.48f*size+.30f*z*z*inv);
 }
 return f;
}
bool readBed(){
 ifstream stream("grain.bin",ios::binary);
 if(!stream)return true;
 bed.resize(M);
 vector<unsigned char> row(4*N);
 for(int y=0;y<N;y++){
  if(!stream.read((char*)row.data(),row.size()))return false;
  for(int x=0;x<N;x++){
   auto f=decode(row.data()+4*x);
   bed[y*N+x]={Factors::pack(f.x),Factors::pack(f.y),Factors::pack(f.uptake)};
  }
 }
 return stream.peek()==EOF;
}
float grain[M],tip[96*96],coverage[M];
bool sharp=false;
double wetResponse=1;
#ifndef TILE
#define TILE 8
#endif
unsigned char footprint[M],reach[M];
unsigned char paper[M*3];uint16_t firstSeen[M];double now=0;
float tooth[M];
double visibility(int i,double mass){
 return 1-exp(-2.55*mass*tooth[i]);
}
void record(int i,double mass){
 if(firstSeen[i]!=65535||mass<=0)return;
 double a=visibility(i,mass);
 auto val=[&](int k,int c){return (int)nearbyint(paper[3*i+k]*(1-a)+c*a);};
 int r=val(0,41),g=val(1,71),b=val(2,3);
 if(g-r>12&&g-b>28&&g<225)firstSeen[i]=lround(now);
}
struct Spot {float developed=0,w=0,c=0,bound=0,dw=0,dc=0;bool listed=false;};
struct Layer {
 static constexpr int T=TILE, W=(N+T-1)/T;
 struct Tile {Spot a[T*T];};
 vector<unique_ptr<Tile>> tiles=vector<unique_ptr<Tile>>(W*W);
 vector<int> active;
 double evap=0;
 size_t visits=0,peak=0,wakes=0;
 Spot& at(int i){
  int x=i%N,y=i/N;
  auto& p=tiles[(y/T)*W+x/T];if(!p)p=make_unique<Tile>();
  return p->a[(y%T)*T+x%T];
 }
 void touch(int i){auto& a=at(i);reach[i]=1;if(!a.listed){a.listed=true;active.push_back(i);}}
 void deposit(int i,double w,double m,double bound,double coverageGain,bool reopen){
  auto& cell=at(i);
  if(w<=0)return;footprint[i]=1;
  if(reopen&&!cell.listed&&cell.bound>0){
   // A settled mark retains its fixed carbon. New water can mobilize only a fraction.
   double release=cell.bound*min(.42,1.-exp(-1.6*w))*wetResponse;
   cell.bound-=release;cell.c+=release;wakes++;
  }
  if(reopen&&cell.w>0){
    double lift=cell.bound*coverageGain*sat(cell.w/.76)*.63*wetResponse;
    cell.bound-=lift;cell.c+=lift;
  }
  touch(i);cell.w+=w;cell.c+=(1-bound)*m;cell.bound+=bound*m;if(!cfg.wettingMs)record(i,cell.bound+cell.c);
 }
 void settle(){
  for(int i:active){auto& a=at(i);a.bound+=a.c;a.c=0;evap+=a.w;a.w=0;a.listed=false;}
  active.clear();
 }
 vector<float> snapshot()const{
  vector<float> out(M);
  for(int id=0;id<W*W;id++)if(tiles[id])
   for(int k=0;k<T*T;k++){int y=id/W*T+k/T,x=id%W*T+k%T;
    if(x<N&&y<N){const auto& a=tiles[id]->a[k];out[y*N+x]=a.bound+a.c;}}
  return out;
 }
void tick(double dt){
 size_t n=active.size(); visits+=n;peak=max(peak,n); if(!n)return;
 for(size_t j=0;j<n;j++){
  int i=active[j];if(at(i).w<.001)continue;
  for(int k:{i-1,i+1,i-N,i+N}){
   if(k<0||k>=M||abs(i%N-k%N)>1)continue;
   double d=at(i).w-at(k).w;if(d<=0)continue;
   double f=min(.16,dt*.006)*(grain[k]*.75+.55);
   if(!bed.empty()){
    double mobility=abs(k-i)==1 ? (bed[i].x+bed[k].x)*.5 : (bed[i].y+bed[k].y)*.5;
    f*=mobility*bed[k].uptake/(160.*160.);
   }
   if(sharp){
    f*=cfg.diffusion;
    if(at(k).w<.06)f*=min(1.,cfg.wick*(.015+.14*sat((grain[k]-.57)*5.)));
   } else if(at(k).w<.015)f*=.28;
   // Leave room for separate pigment diffusion on all four outgoing edges.
   if(!bed.empty())f=min(.17,f);
   double dv=f*d,dc=dv*at(i).c/at(i).w;
   at(i).dw-=dv;at(k).dw+=dv;at(i).dc-=dc;at(k).dc+=dc;touch(k);
   if(at(k).w>.02){
    double dc2=min(.072,dt*.0035)*min(at(i).w,at(k).w)*max(0.f,at(i).c/at(i).w-at(k).c/at(k).w);
    at(i).dc-=dc2;at(k).dc+=dc2;
   }
  }
 }
 size_t kept=0;for(int i:active){
  at(i).w+=at(i).dw;at(i).c+=at(i).dc;at(i).dw=at(i).dc=0;
  assert(at(i).w>-1e-5&&at(i).c>-1e-5);
  double lost=min(double(at(i).w),dt*(.000033+.00025*at(i).w));
  at(i).w-=lost;evap+=lost;
  double fix=at(i).w<.004?at(i).c:at(i).c*(1-exp(-dt*.00048*(.55+grain[i])*(bed.empty()?1.:bed[i].uptake/160.)));
  at(i).c-=fix;at(i).bound+=fix;// Develop optical density as the wetted fibres absorb pigment. Only
  // visible appearance lags. Water and pigment are conserved by transport.
  auto& spot=at(i);
  double mass=spot.bound+spot.c;
  if(cfg.wettingMs>0){
   spot.developed+=(mass-spot.developed)*(1-exp(-dt/(cfg.wettingMs*(.7+.6*grain[i]))));
   if(spot.w<=1e-6)spot.developed=mass;
   record(i,spot.developed);
  } else record(i,mass);
  if(at(i).w<=1e-6){evap+=at(i).w;at(i).w=0;at(i).bound+=at(i).c;at(i).c=0;at(i).listed=false;}
  else active[kept++]=i;
 }
 active.resize(kept);
}
};
struct Sheet {
 unordered_map<uint64_t,Layer> layers;
 Layer& layer(uint64_t id){return layers[id];}
 void tick(double ms){for(auto& pair:layers)if(!pair.second.active.empty())pair.second.tick(ms);}
};
void cellTests(){
 Sheet doc;auto& a=doc.layer(123);auto& other=doc.layer(456);int i=(Layer::T-1)*N+Layer::T-1;
 a.deposit(i,.8,.5,.2,1,true);a.tick(15);
 assert(a.at(i+1).w>0&&a.at(i+N).w>0);
 a.settle();auto old=a.at(i).bound;
 auto visits=a.visits;doc.tick(15);assert(a.visits==visits&&a.active.empty());
 other.deposit(i,.9,.2,.2,1,true);doc.tick(15);assert(a.at(i).bound==old&&a.active.empty());
 a.deposit(i,.6,0,0,1,true);assert(a.wakes==1&&a.at(i).c>0&&a.at(i).bound<old);
 assert(abs(a.at(i).c+a.at(i).bound-old)<1e-6);
 for(int n=0;n<3000&&!a.active.empty();n++)doc.tick(15);
 assert(a.active.empty());visits=a.visits;doc.tick(15);assert(visits==a.visits);
 assert(a.at(i).bound>0);
 cerr<<"PASS: cross-tile flow, idle skip, layer isolation, local pigment release, conservation, resettling\n";
}
struct P {double s,x,y,p,t,tx,ty;};
double sample(double u,double v){
 if(u*u+v*v>=1)return 0;
 double x=clamp(47.5+48*u,0.,94.999),y=clamp(47.5+48*v,0.,94.999);
 int a=int(x),b=int(y),k=b*96+a;x-=a;y-=b;
 return (1-y)*((1-x)*tip[k]+x*tip[k+1])+y*((1-x)*tip[k+96]+x*tip[k+97]);
}
int main(int argc,char** argv){
 if(argc<2)return 1;
 string name=argv[1];
 if(argc==3){
  ifstream params(argv[2]);
  if(!(params>>cfg.gradient>>cfg.grainGain>>cfg.wettingMs>>cfg.diffusion>>cfg.pores>>cfg.strength)
    ||cfg.gradient<0||cfg.gradient>.8||cfg.wettingMs<0||cfg.diffusion<0||cfg.diffusion>.8||cfg.strength<=0||cfg.pores<0||cfg.pores>1)return 2;
  if(params>>cfg.fibre){
   if(!(params>>cfg.wick)||cfg.wick<0||cfg.fibre<0||cfg.fibre>1)return 2;
  }
 }if(name=="middle")wetResponse=.60;
 sharp=(name=="middle")||(name=="wick"||name=="drydown");bool settle=name=="layered"||name=="drydown",fixed=name=="uniform";
 if(!readBed()){cerr<<"Invalid grain.bin dimensions\n";return 2;}
 if(name=="test"){
  unsigned char v[4]={223,3,223,3};
  auto fine=decode(v);v[1]=v[3]=251;auto large=decode(v);
  assert(fine.y>fine.x && large.uptake>fine.uptake);
  cellTests();return 0;
 }
 Sheet doc;auto& sheet=doc.layer(1);
 Tuft brush;brush.feed=name!="sealed";
 ifstream("paper.bin",ios::binary).read((char*)grain,sizeof grain);
 ifstream("bristle.bin",ios::binary).read((char*)tip,sizeof tip);
 fill(firstSeen,firstSeen+M,65535);ifstream("rgb",ios::binary).read((char*)paper,3*M);for(int i=0;i<M;i++){
  double g=grain[i];
  // The paper's fibre direction is stationary in document space.
  if(cfg.fibre>0){
   double band=0;
   for(int k=-3;k<=3;k++)band+=grain[(i+M+k*N)%M]*(4-abs(k))/16.;
   g=clamp(g+cfg.fibre*(.5+1.45*(band-.5)-g),0.,1.);
  }
  double fleck=1-cfg.pores*sat((.26-g)*12.);
  tooth[i]=clamp(1+cfg.grainGain*(g-.5),.38,1.8)*fleck;
 }
 ifstream in("path.txt");ofstream log(name+"_profile.csv");log<<"time,path,spread,tip,neck,belly,root,water_out,pigment_out,base_feed\n";
 vector<int> covered;P a={},b;double clock=0,waterOut=0,pigOut=0;int count=0;
 while(in>>b.s>>b.x>>b.y>>b.p>>b.t>>b.tx>>b.ty){
  bool down=!count||b.s!=a.s;
  if(down){for(int k:covered)coverage[k]=0;covered.clear();
   if(settle)sheet.settle();
   brush.advance(b.t-a.t,0,0,0,true);a=b;
  }
  int steps=max(1,int(ceil(hypot(b.x-a.x,b.y-a.y)/1.9)));
  for(int h=1;h<=steps;h++){
   double f=double(h)/steps,dt=(b.t-a.t)/steps,tm=a.t+(b.t-a.t)*f;
   while(clock+15<=tm){now=clock+15;doc.tick(15);clock+=15;}now=tm;
   double p=a.p+(b.p-a.p)*f,x=a.x+(b.x-a.x)*f,y=a.y+(b.y-a.y)*f;
   double den=max(1.,b.t-a.t);brush.advance(dt,p,(b.x-a.x)/den,(b.y-a.y)/den,false);
   double r=max(.5,60.765*p),ang=atan2(b.ty,b.tx),cs=cos(ang),sn=sin(ang);
   for(int yy=max(0,int(y-r));yy<=min(N-1,int(y+r));yy++)for(int xx=max(0,int(x-r));xx<=min(N-1,int(x+r));xx++){
    int i=yy*N+xx;double dx=(xx+.5-x)/r,dy=(yy+.5-y)/r,u=dx*cs+dy*sn,v=dy*cs-dx*sn;
    double mask=sample(u,v);if(mask<=0)continue;
    if(coverage[i]==0)covered.push_back(i);double da=mask*(1-coverage[i]);coverage[i]+=da;
    if(da<1e-7)continue;
    int bundle=clamp(int((v+1)*B*.5),0,B-1),level=clamp(int((u+1)*.5*(1+3.8*brush.splay)),0,L-1);
    double squeeze=clamp(1.+.7*(p-brush.splay)+brush.lag[0]*dx+brush.lag[1]*dy,.48,1.48);
    double demand=da*(.97+.20*(grain[i]-.5))*(fixed?1.:squeeze);
    // An already saturated sheet draws less. Return a fraction of bound colour to suspension.
    if(name=="meld" || (sharp&&!settle)){
      double wet=sat(sheet.at(i).w/.76);
      demand*=1.-.88*wet*wetResponse;
      
    }
    auto [w,m]=fixed?make_pair(demand,.84*demand):brush.draw(bundle,level,demand);
    waterOut+=w;pigOut+=m;
    double bound=sharp?(.13+.27*grain[i])*(1.-.75*sat(sheet.at(i).w)):0.;
    sheet.deposit(i,w,m,bound,da,(name=="meld"||sharp)&&!settle);
   }
  }
  brush.check();
  log<<b.t<<","<<b.s<<","<<brush.splay<<","<<brush.fill(0)<<","<<brush.fill(2)<<","<<brush.fill(5)<<","<<brush.fill(9)<<","<<waterOut<<","<<pigOut<<","<<brush.added<<"\n";
  count++;a=b;
 }
 assert(count==906);
 for(int t=0;t<160;t++){now+=15;doc.tick(15);}ofstream("lab_"+name+".first",ios::binary).write((char*)firstSeen,2*M);
 double mw=0,mp=0;
 auto result=sheet.snapshot();for(float mass:result)mp+=mass;
 for(int i:sheet.active)mw+=sheet.at(i).w;
 double evap=sheet.evap;
 cerr<<"peak "<<sheet.peak<<" visits "<<sheet.visits<<" wakes "<<sheet.wakes<<" active at snapshot "<<sheet.active.size()<<"\n";
 cerr<<setprecision(10)<<name<<" water "<<waterOut<<" pigment "<<pigOut<<" evaporated "<<evap<<" discrepancies "<<mw+evap-waterOut<<" "<<mp-pigOut<<"\n";
 assert(abs(mw+evap-waterOut)<1e-5*waterOut&&abs(mp-pigOut)<1e-5*pigOut);
 int tiles=0;for(auto& ptr:sheet.tiles)if(ptr)tiles++;
 cerr<<"tile width "<<Layer::T<<" allocated "<<tiles<<" capacity "<<tiles*Layer::T*Layer::T<<" grid bytes "<<tiles*sizeof(Layer::Tile)+sheet.tiles.size()*sizeof(unique_ptr<Layer::Tile>)<<"\n";
 // Use identical optics for first appearance and the final image.
 vector<unsigned char> rgb(3*M);
 int inkRGB[3]={41,71,3};
 for(int i=0;i<M;i++){
  double alpha=visibility(i,result[i]);
  for(int c=0;c<3;c++)rgb[3*i+c]=nearbyint(paper[3*i+c]*(1-alpha)+inkRGB[c]*alpha);
 }
 ofstream ppm("lab_"+name+".ppm",ios::binary);
 ppm<<"P6\n"<<N<<" "<<N<<"\n255\n";ppm.write((char*)rgb.data(),rgb.size());
 ofstream(name+".contact",ios::binary).write((char*)footprint,M);
 ofstream(name+".reach",ios::binary).write((char*)reach,M);
 ofstream(name+".f32",ios::binary).write((char*)result.data(),M*sizeof(float));
}
