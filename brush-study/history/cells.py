from pathlib import Path
s=Path('tuft.cpp').read_text().replace('#include <iomanip>', '''#include <iomanip>
#include <memory>
#include <unordered_map>
#include <cstdint>''')
i=s.index('float grain[M]');j=s.index('void tick(',i)
s=s[:i]+'''float grain[M],tip[96*96],coverage[M];
bool sharp=false;
struct Spot {float w=0,c=0,bound=0,dw=0,dc=0;bool listed=false;};
struct Layer {
 static constexpr int T=32, W=(N+T-1)/T;
 struct Tile {Spot a[T*T];};
 array<unique_ptr<Tile>,W*W> tiles;
 vector<int> active;
 double evap=0;
 size_t visits=0,peak=0,wakes=0;
 Spot& at(int i){
  int x=i%N,y=i/N;
  auto& p=tiles[(y/T)*W+x/T];if(!p)p=make_unique<Tile>();
  return p->a[(y%T)*T+x%T];
 }
 void touch(int i){auto& a=at(i);if(!a.listed){a.listed=true;active.push_back(i);}}
 void deposit(int i,double w,double m,double bound,double coverageGain,bool reopen){
  auto& cell=at(i);
  if(w<=0)return;
  if(reopen&&!cell.listed&&cell.bound>0){
   // A settled mark retains its fixed carbon. New water can mobilize only a fraction.
   double release=cell.bound*min(.42,1.-exp(-1.6*w));
   cell.bound-=release;cell.c+=release;wakes++;
  }
  if(reopen&&cell.w>0){
    double lift=cell.bound*coverageGain*sat(cell.w/.76)*.63;
    cell.bound-=lift;cell.c+=lift;
  }
  touch(i);cell.w+=w;cell.c+=(1-bound)*m;cell.bound+=bound*m;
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
''' +s[j:]
s=s.replace('size_t n=active.size();','size_t n=active.size(); visits+=n;peak=max(peak,n); if(!n)return;')
s=s.replace('for(int i:active){\n  water[i]+=','size_t kept=0;for(int i:active){\n  water[i]+=')
s=s.replace('fixedInk[i]+=fix;','''fixedInk[i]+=fix;
  if(water[i]<=1e-6){evap+=water[i];water[i]=0;fixedInk[i]+=ink[i];ink[i]=0;at(i).listed=false;}
  else active[kept++]=i;''')
s=s.replace('}\n}\nstruct P','''}
 active.resize(kept);
}
};
struct Sheet {
 unordered_map<uint64_t,Layer> layers;
 Layer& layer(uint64_t id){return layers[id];}
 void tick(double ms){for(auto& pair:layers)if(!pair.second.active.empty())pair.second.tick(ms);}
};
void cellTests(){
 Sheet doc;auto& a=doc.layer(123);auto& other=doc.layer(456);int i=31*N+31;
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
 cerr<<"PASS: cross-tile flow, idle skip, layer isolation, local pigment release, conservation, resettling\\n";
}
struct P''')
i=s.index('struct P ');code=s[:i]
for k,v in [('water','w'),('ink','c'),('fixedInk','bound'),('dm','dc'),('dw','dw')]:
 for x in ['i','k']:code=code.replace(k+'['+x+']','at('+x+').'+v)
s=code+s[i:]
s=s.replace('Tuft brush;', '''if(name=="test"){cellTests();return 0;}
 Sheet doc;auto& sheet=doc.layer(1);
 Tuft brush;''')
s=s.replace('if(settle)for(int i:active){fixedInk[i]+=ink[i];ink[i]=0;evap+=water[i];water[i]=0;}','if(settle)sheet.settle();')
s=s.replace('tick(15);clock','doc.tick(15);clock').replace('t++)tick(15);','t++)doc.tick(15);')
s=s.replace('double lift=fixedInk[i]*da*wet*.63;\n      fixedInk[i]-=lift;ink[i]+=lift;','')
s=s.replace('waterOut+=w;pigOut+=m;touch(i);water[i]+=w;', 'waterOut+=w;pigOut+=m;')
s=s.replace('sat(water[i]-w)','sat(water[i])').replace('fixedInk[i]+=bound*m;ink[i]+=(1.-bound)*m;','sheet.deposit(i,w,m,bound,da,(name=="meld"||sharp)&&!settle);')
s=s.replace('for(int i:active){mw+=water[i];mp+=fixedInk[i]+ink[i];fixedInk[i]+=ink[i];}', '''auto result=sheet.snapshot();for(float mass:result)mp+=mass;
 for(int i:sheet.active)mw+=sheet.at(i).w;
 double evap=sheet.evap;
 cerr<<"peak "<<sheet.peak<<" visits "<<sheet.visits<<" wakes "<<sheet.wakes<<" active at snapshot "<<sheet.active.size()<<"\\n";''')
s=s.replace('(char*)fixedInk,sizeof fixedInk','(char*)result.data(),M*sizeof(float)').replace('sat(water[i]', 'sat(sheet.at(i).w')
s=s.replace('if(name=="meld"||sharp)', 'if(name=="meld"||sharp)')
s=s.replace('if(name=="meld" || sharp)', 'if(name=="meld" || (sharp&&!settle))')
s=s.replace('if(name=="meld" ||sharp)', 'if(name=="meld" ||(sharp&&!settle))')
s=s.replace('if(name=="meld" || sharp)', 'if(name=="meld" || (sharp&&!settle))')
s=s.replace('if(name=="meld" ||sharp)', 'if(name=="meld" ||(sharp&&!settle))')
s=s.replace('if(name=="meld" || sharp)', 'if(name=="meld" || (sharp&&!settle))')
Path('cells.cpp').write_text(s)
