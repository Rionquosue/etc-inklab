from pathlib import Path
from PIL import Image
Image.open('rice-paper.png').convert('RGB').tobytes()
Path('rgb').write_bytes(Image.open('rice-paper.png').convert('RGB').tobytes())
s=Path('cells.cpp').read_text().replace('struct Spot {','''unsigned char paper[M*3];uint16_t firstSeen[M];double now=0;
void record(int i,float mass){
 if(firstSeen[i]!=65535||mass<.045)return;
 double a=1-exp(-2.55*mass*clamp(1+1.12*(grain[i]-.5),.3,1.6));
 auto val=[&](int k,int c){return (int)nearbyint(paper[3*i+k]*(1-a)+c*a);};
 int r=val(0,41),g=val(1,71),b=val(2,3);
 if(g-r>12&&g-b>28&&g<225)firstSeen[i]=lround(now);
}
struct Spot {''').replace('cell.bound+=bound*m;', 'cell.bound+=bound*m;record(i,cell.bound+cell.c);').replace('at(i).bound+=fix;', 'at(i).bound+=fix;record(i,at(i).bound+at(i).c);').replace('ifstream in("path.txt");','fill(firstSeen,firstSeen+M,65535);ifstream("rgb",ios::binary).read((char*)paper,3*M);ifstream in("path.txt");').replace('doc.tick(15);clock+=15;}','now=clock+15;doc.tick(15);clock+=15;}now=tm;').replace('t++)doc.tick(15);','t++){now+=15;doc.tick(15);}ofstream("lab_"+name+".first",ios::binary).write((char*)firstSeen,2*M);')
Path('trace.cpp').write_text(s)
