use vectorcraft_engine::{Session,cmd::rasterpaint::{begin,points_of}};
use serde_json::{Value,json};
fn read(p:&str)->Value{serde_json::from_slice(&std::fs::read(p).unwrap()).unwrap()}
fn main(){
 for name in std::env::args().skip(1){
 let mut s=Session::new();s.execute("file.new",&json!({"width":2000,"height":2000})).unwrap();
 let mut brush=read("brush.json");
 if name=="angle"{brush["tipAngleFrom"]=json!("tilt");}
 if std::env::var_os("DRY").is_some(){brush["inkLoad"]=json!(0);}
 let a=read(&format!("{}_etc.json",if name=="angle"{"guided"}else{&name}));
 let mut cache=None;let mut offset=(0,0);
 for (i,row) in a.as_array().unwrap().iter().enumerate(){
 brush=read("variable_commands.json")[i]["params"].clone(); let mut stroke=begin(&s,&brush,cache.as_ref()).unwrap();
 let (area,w,h,target)=stroke.frame();
 if i>0{assert!(target.is_some())}
 assert_eq!((w,h),(area.width() as u32,area.height() as u32));
 offset=((-area.x0)as u32,(-area.y0)as u32);
 let pts=points_of(row,"paint").unwrap();
 for pair in pts.chunks(2){stroke.add(pair);}
 cache=Some(stroke.finish(&mut s).unwrap().1);
 }
 let img=cache.unwrap().pixels;
 let mut v=Vec::new();
 for y in 0..2000{for x in 0..2000{v.extend(img.get_pixel(x+offset.0,y+offset.1).0);}}
 let mode=if std::env::var_os("DRY").is_some(){"dry"}else{"wet"};
 std::fs::write(format!("{mode}_{name}.rgba"),v).unwrap();println!("{mode} {name} complete");
 }}
