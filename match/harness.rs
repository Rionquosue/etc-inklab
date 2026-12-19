
#[cfg(test)]
mod replay_match {
    use super::*;
    use serde_json::{Value, json};

    fn green(px: &[u8]) -> bool {
        let (r, g, b) = (i32::from(px[0]), i32::from(px[1]), i32::from(px[2]));
        g - r > 12 && g - b > 28 && g < 225
    }

    #[test]
    fn replay_match() {
        let dir = std::env::var("MATCH_DIR").expect("MATCH_DIR");
        let configs: Vec<Value> = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/configs.json")).unwrap()).unwrap();
        let data: Value = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/strokes2k.json")).unwrap()).unwrap();
        let target = image::open(format!("{dir}/target_mask.png")).unwrap().to_luma8();
        let n = 2000u32;
        let wmax = data["width_max"].as_f64().unwrap();
        let mut results = Vec::new();
        for (ci, c) in configs.iter().enumerate() {
            let h = sessions::create();
            crate::calls::execute(h, "file.new", &json!({"width": n, "height": n}).to_string());
            let gamma = c["pressureGamma"].as_f64().unwrap_or(1.0);
            let size_scale = c["sizeScale"].as_f64().unwrap_or(1.0);
            let time_scale = c["timeScale"].as_f64().unwrap_or(1.0);
            let mut p = c["brush"].clone();
            p["view"] = json!({"x": 0, "y": 0, "width": n, "height": n});
            p["zoom"] = json!(1);
            p["size"] = json!(wmax * size_scale);
            for s in data["strokes"].as_array().unwrap() {
                let pts: Vec<Value> = s.as_array().unwrap().iter().map(|q| {
                    let w = q[2].as_f64().unwrap();
                    json!([q[0], q[1], (w / wmax).clamp(0.0, 1.0).powf(gamma).max(0.02), q[3].as_f64().unwrap() * time_scale])
                }).collect();
                let b = begin(h, &p.to_string());
                assert!(b.contains("\"ok\""), "{b}");
                for ch in pts.chunks(2) { add(h, &Value::Array(ch.to_vec()).to_string()); }
                end(h);
            }
            let px = crate::calls::render(h, 0.0, 0.0, n, n, 1.0).unwrap();
            sessions::destroy(h);
            let (mut inter, mut uni, mut ours, mut theirs) = (0u64, 0u64, 0u64, 0u64);
            let (mut sum, mut sum2, mut cnt) = (0f64, 0f64, 0u64);
            for i in 0..(n * n) as usize {
                let o = green(&px[i * 4..i * 4 + 4]);
                let t = target.as_raw()[i] > 0;
                if o { ours += 1; }
                if t { theirs += 1; }
                if o && t { inter += 1; }
                if o || t { uni += 1; }
                if o {
                    let q = &px[i * 4..i * 4 + 3];
                    let l = (0.299 * f64::from(q[0]) + 0.587 * f64::from(q[1]) + 0.114 * f64::from(q[2])) / 255.0;
                    sum += l; sum2 += l * l; cnt += 1;
                }
            }
            let mean = if cnt > 0 { sum / cnt as f64 } else { 1.0 };
            let std = if cnt > 0 { (sum2 / cnt as f64 - mean * mean).max(0.0).sqrt() } else { 0.0 };
            results.push(json!({"i": ci, "iou": inter as f64 / uni.max(1) as f64, "precision": inter as f64 / ours.max(1) as f64, "recall": inter as f64 / theirs.max(1) as f64, "lum_mean": mean, "lum_std": std}));
            if c["save"].as_bool().unwrap_or(false) {
                image::RgbaImage::from_raw(n, n, px).unwrap().save(format!("{dir}/render_{}.png", c["name"].as_str().unwrap_or("x"))).unwrap();
            }
        }
        std::fs::write(format!("{dir}/results.json"), serde_json::to_string(&results).unwrap()).unwrap();
    }
}
