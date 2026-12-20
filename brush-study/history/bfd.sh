set -eu
R=$HOME/Documents/ExTemporeCreare/engine/target/release/build
args=()
for d in "$R"/*/*/out;do args+=("-Ldependency=$d");done
rustc -C link-arg=-fuse-ld=bfd -C link-arg=-Wl,--no-keep-memory -C strip=debuginfo --edition 2024 render.rs "${args[@]}" --extern vectorcraft_engine=$(find "$R/vectorcraft-engine" -name '*.rlib'|head -1) --extern serde_json=$(find "$R/serde_json" -name '*.rlib'|head -1) -o etc-test
