#[path="inkmaps.rs"] mod inkmaps;
fn main() {let b:Vec<u8>=inkmaps::bristle_tip().iter().flat_map(|x|x.to_le_bytes()).collect();std::fs::write("bristle.bin",b).unwrap();}
