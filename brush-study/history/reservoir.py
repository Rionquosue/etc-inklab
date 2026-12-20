from pathlib import Path
p=Path('anglelab/src/replay.rs')
s=p.read_text().replace('let mut hot: Option', '''// One dip for the whole drawing. Core feeds eight local bristle bundles.
        let brush_mode = std::env::var("BRUSH_MODE").unwrap_or_default();
        let finite = brush_mode == "load" || brush_mode == "both";
        let inertia = brush_mode == "motion" || brush_mode == "both";
        let reserve = f(&cfg, "reservoir_area", 0.22)*((w*h) as f64)*water as f64;
        let charge = f(&cfg, "tip_fraction", 0.095);
        let total = [reserve,reserve * f(&cfg, "dip_concentration",0.40)];
        let capacity = total.map(|q| q*charge/8.);
        let mut core=total.map(|q| q*(1.-charge));
        let mut tips=[capacity;8];
        let mut spent=[0.;2];
        let mut last:Option<(f64,f64,f64,usize)>=None;
        let mut velocity=[0.;2]; let mut slosh=[0.;2];let mut last_pressure=0.;
        let mut log=String::from("ms,path,water_left,pigment_left,slosh_x,slosh_y,water_out,pigment_out,tip_water,tip_pigment\\n");
        let mut hot: Option''').replace('if sst[sid].is_none() {','''let now=dabs[di-1].0;
                let (prev_t,px,py,prev_id)=last.unwrap_or((now,cx,cy,sid));
                let dt=(now-prev_t).max(0.);
                let pressure=(2.*r/(size_scale*data["width_max"].as_f64().unwrap())).clamp(0.,1.);
                if prev_id!=sid { velocity=[0.;2]; slosh=[0.;2]; last_pressure=0.; }
                let mut squeeze=0.;
                if dt>0. && prev_id==sid {
                    let u=1.-(-dt/18.).exp();
                    for (j,delta) in [cx-px,cy-py].iter().enumerate() {
                        let v=(delta*2000./w as f64/dt).clamp(-9.,9.);
                        let dv=(v-velocity[j])*u;
                        velocity[j]+=dv;
                        slosh[j]=(slosh[j]*(-dt/45.).exp()-0.16*dv).clamp(-0.65,0.65);
                    }
                    squeeze=((pressure-last_pressure)*12./dt).clamp(-0.25,0.35);
                }
                last=Some((now,cx,cy,sid)); last_pressure=pressure;
                let before_dab=spent;
                if finite {
                    for j in 0..2 {
                        let tau=if j==0 {95.} else {155.};
                        let fraction=1.-(-dt/tau).exp();
                        let fullness=(core[j]/(total[j]*(1.-charge))).max(0.).sqrt();
                        let demand:f64=tips.iter().map(|t|(capacity[j]*fullness-t[j]).max(0.)*fraction).sum();
                        let scale=(core[j]/demand.max(1e-18)).min(1.);
                        for t in &mut tips {
                            let q=(capacity[j]*fullness-t[j]).max(0.)*fraction*scale;
                            t[j]+=q; core[j]=(core[j]-q).max(0.);
                        }
                    }
                }
                if sst[sid].is_none() {''').replace('let mut c = wv * dsty;', '''let bundle=(((dy*ca-dx*sa+1.)*4.).floor() as usize).min(7);
                    let bias=if inertia {(1.+squeeze+slosh[0]*dx+slosh[1]*dy).clamp(0.25,1.75)} else {1.};
                    let water_ratio=if finite {(tips[bundle][0]/capacity[0]).sqrt()} else {1.};
                    let pigment_ratio=if finite {(tips[bundle][1]/capacity[1]).sqrt()} else {1.};
                    let mut amount=wv as f64*bias*water_ratio;
                    if finite {amount=amount.min(tips[bundle][0]);}
                    let wv=amount as f32;
                    let mut c=wv*dsty*(pigment_ratio/water_ratio.max(0.5)) as f32;
                    if finite {c=c.min(tips[bundle][1] as f32);}''').replace('laid[k] += c;', '''if finite {
                        assert_ne!(glaze,1,"lift accounting requires a separate recycled mass channel");
                        for (j,q) in [wv as f64,c as f64].into_iter().enumerate() {
                            tips[bundle][j]=(tips[bundle][j]-q).max(0.);spent[j]+=q;
                        }
                    } else {spent[0]+=wv as f64;spent[1]+=c as f64;}
                    laid[k] += c;''').replace('if last_dab[sid] == di - 1', '''let left=[0,1].map(|j|core[j]+tips.iter().map(|t|t[j]).sum::<f64>());
                if finite {for j in 0..2 {assert!((total[j]-spent[j]-left[j]).abs()<1e-6*total[j]);}}
                log.push_str(&format!("{now},{sid},{},{},{},{},{},{},{},{}\\n",left[0]/total[0],left[1]/total[1],slosh[0],slosh[1],spent[0]-before_dab[0],spent[1]-before_dab[1],(left[0]-core[0])/(capacity[0]*8.),(left[1]-core[1])/(capacity[1]*8.)));
                if last_dab[sid] == di - 1''').replace('pool.finish();','''std::fs::write(format!("{dir}/brush.csv"),log).unwrap();
        pool.finish();''')
p.write_text(s)
