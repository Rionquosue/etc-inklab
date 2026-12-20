set -eu
R=$HOME/Documents/ExTemporeCreare/engine/target/release/build
args=()
for d in "$R"/*/*/out;do args+=("-Ldependency=$d");done
rustc --edition 2024 verify.rs "${args[@]}" --extern vectorcraft_engine=$(find "$R/vectorcraft-engine" -name '*.rlib'|head -1) --extern serde_json=$(find "$R/serde_json" -name '*.rlib'|head -1) -o verify
./verify *_etc.json
