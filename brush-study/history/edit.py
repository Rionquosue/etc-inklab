from pathlib import Path
s=Path('../cells.cpp').read_text().replace('bool sharp=false;', '''bool sharp=false;
double wetResponse=1;
#ifndef TILE
#define TILE 8
#endif
unsigned char footprint[M],reach[M];''').replace('T=32','T=TILE').replace('array<unique_ptr<Tile>,W*W> tiles;', 'vector<unique_ptr<Tile>> tiles=vector<unique_ptr<Tile>>(W*W);').replace('if(!a.listed){','reach[i]=1;if(!a.listed){').replace('if(w<=0)return;', 'if(w<=0)return;footprint[i]=1;').replace('*.63;', '*.63*wetResponse;').replace('min(.42,1.-exp(-1.6*w))','min(.42,1.-exp(-1.6*w))*wetResponse').replace('string name=argv[1];sharp=', '''if(argc<2)return 1;
 string name=argv[1];if(name=="middle")wetResponse=.60;
 sharp=(name=="middle")||''').replace('.88*wet;', '.88*wet*wetResponse;').replace('if(down){fill(coverage,coverage+M,0);','if(down){for(int k:covered)coverage[k]=0;covered.clear();').replace('P a={},b;', 'vector<int> covered;P a={},b;').replace('double da=mask','if(coverage[i]==0)covered.push_back(i);double da=mask').replace('int i=31*N+31;', 'int i=(Layer::T-1)*N+Layer::T-1;').replace('ofstream(name+".f32"', '''int tiles=0;for(auto& ptr:sheet.tiles)if(ptr)tiles++;
 cerr<<"tile width "<<Layer::T<<" allocated "<<tiles<<" capacity "<<tiles*Layer::T*Layer::T<<" grid bytes "<<tiles*sizeof(Layer::Tile)+sheet.tiles.size()*sizeof(unique_ptr<Layer::Tile>)<<"\\n";
 ofstream(name+".contact",ios::binary).write((char*)footprint,M);
 ofstream(name+".reach",ios::binary).write((char*)reach,M);
 ofstream(name+".f32"''')
Path('cells.cpp').write_text(s)
