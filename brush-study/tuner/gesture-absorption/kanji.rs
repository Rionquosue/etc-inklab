use etc_ink::*;
struct Xuan(Vec<u8>, Vec<u8>);
impl Paper for Xuan {
    fn relief(&self, x: usize, y: usize) -> f32 {
        let i = 4 * (2000 * y + x);
        f32::from_le_bytes(self.0[i..i + 4].try_into().unwrap())
    }
    fn factors(&self, x: usize, y: usize) -> [f32; 3] {
        let k = 4 * (2000 * y + x);
        let w = |i: usize| u16::from_le_bytes([self.1[i], self.1[i + 1]]);
        response([w(k), w(k + 2)], [[1., 0.], [0., 1.]])
    }
}
fn main() {
    let mut paper = Xuan(
        std::fs::read("run/paper.bin").unwrap(),
        std::fs::read("run/grain.bin").unwrap(),
    );
    let mut s = Sheet::new(
        640,
        640,
        Settings {
            strands: true,
            ..Settings::default()
        },
    );
    let args: Vec<_> = std::env::args().collect();
    let speed: f64 = args[1].parse().unwrap();
    let mut time = 0.;
    let paths: &[&[[f64; 4]]] = &[
        &[
            [261., 55., 10., 0.],
            [310., 76., 48., 48.],
            [345., 95., 81., 46.],
            [357., 108., 39., 16.],
        ],
        &[
            [169., 200., 16., 0.],
            [196., 208., 54., 24.],
            [287., 189., 36., 50.],
            [332., 185., 78., 36.],
            [326., 226., 60., 38.],
            [324., 422., 55., 102.],
            [327., 530., 74., 60.],
            [314., 560., 83., 32.],
            [264., 522., 32., 21.],
            [226., 492., 3., 11.],
        ],
        &[
            [61., 313., 9., 0.],
            [94., 324., 53., 22.],
            [210., 297., 37., 46.],
            [235., 304., 69., 26.],
            [202., 372., 64., 38.],
            [131., 452., 42., 36.],
            [43., 518., 3., 24.],
        ],
        &[
            [492., 185., 18., 0.],
            [499., 211., 69., 24.],
            [460., 253., 57., 23.],
            [407., 293., 31., 20.],
            [361., 319., 3., 15.],
        ],
        &[
            [327., 250., 9., 0.],
            [369., 322., 36., 40.],
            [448., 416., 68., 49.],
            [523., 475., 89., 41.],
            [565., 492., 57., 17.],
            [616., 502., 3., 16.],
        ],
    ];
    for path in paths {
        for i in 0..path.len() - 1 {
            let a = path[i];
            let b = path[i + 1];
            let steps = ((b[0] - a[0]).hypot(b[1] - a[1]) / 4.).ceil() as usize;
            for h in (if i == 0 { 0 } else { 1 })..=steps {
                let u = h as f64 / steps as f64;
                let pos = |k: usize| {
                    let m = (b[k] - path[i.saturating_sub(1)][k]) * 0.5;
                    let n = (path[(i + 2).min(path.len() - 1)][k] - a[k]) * 0.5;
                    a[k] + (b[k] - a[k]) * u * u * (3. - 2. * u)
                        + u * (1. - u) * (m * (1. - u) - n * u)
                };
                let pressure = (a[2] + u * (b[2] - a[2])) / 100.;
                if h > 0 {
                    time += b[3] / steps as f64 / speed;
                }
                s.push(
                    Sample {
                        x: pos(0),
                        y: pos(1),
                        pressure,
                        radius: 40. * pressure.powf(0.66),
                        angle: 0.65,
                        flow: 1.,
                        aspect: 1.,
                        time,
                    },
                    i == 0 && h == 0,
                    &mut paper,
                    &[1.; 9216],
                );
            }
        }
        time += 85.;
    }
    s.advance(time + 160., &mut paper);
    let mut mass=vec![];
    let mut data = vec![];
    for y in 0..640 {
        for x in 0..640 {
            mass.extend_from_slice(&s.pixel(x,y,true).0.to_le_bytes());
            data.push((255. * (-s.pixel(x, y, true).1).exp()) as u8)
        }
    }
    std::fs::write(format!("{}.mass",args[2]),mass).unwrap();
    std::fs::write(&args[2], data).unwrap();
}
