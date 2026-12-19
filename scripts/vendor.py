import os,re,shutil,sys,tomlkit
src,dst=sys.argv[1],sys.argv[2]
sel={}
for d in os.listdir(src):
    m=re.match(r'^((?:craft-[a-z-]+?|hayro-(?:cmap|interpret|jbig2|postscript|syntax)|krilla|linesweeper))-\d+\.\d+\.\d+$',d)
    if m: sel[m.group(1)]=d
os.makedirs(dst,exist_ok=True)
DROP_DIRS={'tests','benches','examples','fuzz'}
for name,d in sel.items():
    out=os.path.join(dst,name)
    shutil.rmtree(out,ignore_errors=True)
    shutil.copytree(os.path.join(src,d),out,ignore=lambda p,n:[x for x in n if (p==os.path.join(src,d) and x in DROP_DIRS) or x in('.cargo-checksum.json','Cargo.toml.orig','.cargo_vcs_info.json','Cargo.lock')])
    doc=tomlkit.parse(open(os.path.join(out,'Cargo.toml')).read())
    removed=set()
    def fix(tbl):
        if tbl is None: return
        for dep in list(tbl.keys()):
            spec=tbl[dep]
            if not hasattr(spec,'get'): continue
            pkg=spec.get('package',dep)
            if 'git' in spec or 'path' in spec:
                if pkg in sel and pkg!=name:
                    for k in ('git','rev','branch','tag'): spec.pop(k,None)
                    spec['path']='../'+pkg
                elif pkg.startswith('vectorcraft-') and pkg in ('vectorcraft-geom','vectorcraft-pathops'):
                    for k in ('git','rev','branch','tag','version'): spec.pop(k,None)
                    spec['path']='../../../engine/crates/'+pkg.split('-',1)[1]
                else:
                    del tbl[dep]; removed.add(dep)
    for k in ('dev-dependencies','dev_dependencies'):
        if k in doc: del doc[k]
    fix(doc.get('dependencies')); fix(doc.get('build-dependencies'))
    for tg,tt in list(doc.get('target',{}).items()):
        for k in ('dev-dependencies',):
            if k in tt: del tt[k]
        fix(tt.get('dependencies')); fix(tt.get('build-dependencies'))
    for k in ('test','bench','example'):
        if k in doc: del doc[k]
    if 'features' in doc:
        for f,lst in doc['features'].items():
            keep=[x for x in lst if not any(x==r or x=='dep:'+r or x.startswith(r+'/') or x.startswith(r+'?/') for r in removed)]
            lst.clear(); lst.extend(keep)
    lints=doc.setdefault('lints',tomlkit.table())
    rust=lints.setdefault('rust',tomlkit.table())
    rust['warnings']='allow'
    pk=doc['package']
    for k in ('autotests','autobenches','autoexamples'): pk[k]=False
    open(os.path.join(out,'Cargo.toml'),'w').write(tomlkit.dumps(doc))
    print(name, 'removed deps:', sorted(removed) or '-')

p=os.path.join(dst,'craft-svg/src/paths.rs'); t=open(p).read()
old='|inside: &[bool]| inside.iter().any(|v| *v)'
assert old in t; open(p,'w').write(t.replace(old,'|inside: &[usize]| !inside.is_empty()'))
