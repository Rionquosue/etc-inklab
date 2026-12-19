import tomlkit,sys
drop={'craft-eps':['paths'],'craft-gif':['frames'],'craft-image-codecs':['avif-decode','sgi','sunraster'],'craft-mime':['detect'],
 'craft-pdf':['cos','crypt','filters','fonts','paths','raster','write-svg','test-support'],'craft-psd':['test-support'],
 'hayro-jbig2':['image'],'krilla':['pdf'],'linesweeper':['arbitrary','generators']}
for crate,feats in drop.items():
    p=f'{crate}/Cargo.toml'; doc=tomlkit.parse(open(p).read()); F=doc['features']
    gone=set(feats); deps=set()
    for f in feats:
        if f not in F: print('missing',crate,f); continue
        for x in F[f]:
            if x.startswith('dep:'): deps.add(x[4:])
        del F[f]
    for f,lst in F.items():
        keep=[x for x in lst if x not in gone and x.split('/')[0] not in gone]
        if len(keep)!=len(lst): print(crate,'feature',f,'drops',[x for x in lst if x not in keep])
        lst.clear(); lst.extend(keep)
    still=set(x[4:] for l in F.values() for x in l if x.startswith('dep:')) | set(x.split('/')[0].rstrip('?') for l in F.values() for x in l if '/' in x)
    for d in deps-still:
        for tbl in [doc.get('dependencies',{})]+[t.get('dependencies',{}) for t in doc.get('target',{}).values()]:
            if d in tbl and hasattr(tbl[d],'get') and tbl[d].get('optional'):
                del tbl[d]; print(crate,'drops optional dep',d)
    open(p,'w').write(tomlkit.dumps(doc))
