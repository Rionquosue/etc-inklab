from PIL import Image,ImageDraw,ImageFont
import json
D={x['name']:x for x in json.load(open('spatial.json'))}
im=Image.new('RGB',(1780,1210),'#f9f8f4');d=ImageDraw.Draw(im)
def put(x,y,t,size=24,c='#182e2b',bold=True):
 d.text((x,y),t,font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',size),fill=c)
put(46,27,'What changes when ETC replays the pen data?',43)
put(48,93,'Wet brush   /   Same 2,000 × 2,000 canvas and brush settings. Percentages measure ink-mask overlap.',25,'#516961',False)
for i,(k,label) in enumerate([('original/target_rgb','Procreate'),('wet_original','Claude’s paths'),('wet_tip','Nib-only pressure'),('wet_guided','Ink-guided pressure'),('wet_angle','Ink + shaft angle'),('wet_hybrid','Claude + tail repair')]):
 x=46+i%3*568;y=156+i//3*515
 f=Image.open(k+'.png').convert('RGB')
 im.paste(f.crop((430,390,1610,1680)).resize((391,428)),(x,y))
 im.paste(f.crop((511,1470,778,1650)).resize((217,146)),(x+321,y+254))
 d.rectangle((x+320,y+253,x+538,y+400),outline='white',width=3)
 put(x+403,y+211,'Tail detail',19,'#516961')
 put(x,y+440,label,26)
 if i:put(x+402,y+440,'%.1f%%'%(D[k]['iou']*100),26,'#14644b')
put(46,1172,'The green mask misses the pale tip of the flourish. The separate tail check uses brightness in the same fixed crop.',21,'#516961',False)
im.save('../outputs/ETC-comparison.jpg',quality=94)
