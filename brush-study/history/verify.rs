use vectorcraft_engine::cmd::rasterpaint::points_of;
fn main(){
 for path in std::env::args().skip(1){
 let strokes:Vec<serde_json::Value>=serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
 let mut last=-1.;let mut n=0;
 for s in &strokes{
 let pts=points_of(s,"paint").unwrap();
 for p in pts{
 assert!(p.time.unwrap()>last && p.tilt.is_some() && (0.0..=1.0).contains(&p.pressure));
 last=p.time.unwrap();n+=1;
 }}
 println!("{path}: {} strokes, {n} samples, {last} ms",strokes.len());
 }}
