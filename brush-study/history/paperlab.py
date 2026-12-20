from pathlib import Path
from PIL import Image
import numpy as np
src=Path('anglelab/src/replay.rs')
s=src.read_text()
s=s.replace('let ht = smooth(&raw,', '''let raw = match std::env::var("PAPER_HEIGHT") {
            Ok(path) => {
                let bytes = std::fs::read(path).unwrap();
                assert_eq!(bytes.len(), 2*w*h);
                bytes.chunks_exact(2).map(|b| u16::from_le_bytes([b[0],b[1]]) as f32 / 65535.0).collect::<Vec<f32>>()
            },
            Err(_) => raw,
        };
        let ht = smooth(&raw,''')
src.write_text(s)
np.array(Image.open('rice-height.png').resize((500,500),Image.Resampling.BOX),dtype='<u2').tofile('height500.raw')
