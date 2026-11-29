#!/usr/bin/env python3
"""Convert documentation images to WebP Q75; validate the committed asset inventory."""
import argparse,concurrent.futures,hashlib,json,pathlib,re,tempfile,urllib.parse

ROOT=pathlib.Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'_tools/webp-assets.json'
QUALITY=75
METHOD=6
FORMATS={'.png','.jpg','.jpeg','.gif','.bmp','.tif','.tiff','.webp','.svg'}
SKIP={'.git','_site','_tools','vendor','.bundle','.venv','__pycache__'}
TEXT={'.md','.html','.css','.scss','.yml','.yaml','.json','.xml','.txt','.haml','.rb'}

def sha(data):return hashlib.sha256(data).hexdigest()
def assets():
    return sorted(p for p in ROOT.rglob('*') if p.is_file() and p.suffix.lower() in FORMATS and not SKIP.intersection(p.relative_to(ROOT).parts))

def check():
    if not MANIFEST.is_file():raise ValueError('Missing image inventory; run _tools/webp_assets.py convert')
    manifest=json.loads(MANIFEST.read_text());records={r['path']:r for r in manifest['images']}
    if manifest.get('quality')!=QUALITY or manifest.get('method')!=METHOD:raise ValueError('Image inventory must use WebP Q75, method 6')
    found=assets();actual={p.relative_to(ROOT).as_posix() for p in found}
    for p in found:
        name=p.relative_to(ROOT).as_posix();data=p.read_bytes()
        if p.suffix.lower()!='.webp' or data[:4]!=b'RIFF' or data[8:12]!=b'WEBP':raise ValueError('Documentation images must be WebP Q75: '+name)
        if name not in records or sha(data)!=records[name]['sha256']:raise ValueError('Unregistered/changed image; run WebP conversion: '+name)
    if actual!=set(records):raise ValueError('Image inventory contains missing assets; run WebP conversion')
    print(f'Image policy OK: {len(found)} WebP Q75 files, {sum(p.stat().st_size for p in found):,} bytes')

def encode(job):
    # check mode deliberately has no Pillow dependency.
    from PIL import Image,ImageOps
    source,destination=map(pathlib.Path,job);before=source.read_bytes()
    with Image.open(source) as original:
        if getattr(original,'n_frames',1)!=1:raise ValueError('Preserve animation with an explicit animated WebP workflow: '+str(source))
        im=ImageOps.exif_transpose(original).convert('RGBA');profile=original.info.get('icc_profile')
        options={'icc_profile':profile} if profile else {}
        im.save(destination,'WEBP',quality=QUALITY,method=METHOD,lossless=False,exact=True,**options)
        with Image.open(destination) as result:
            if result.size!=im.size or result.info.get('icc_profile')!=profile:raise ValueError('Image dimensions/ICC changed: '+str(source))
            if result.convert('RGBA').getchannel('A').tobytes()!=im.getchannel('A').tobytes():raise ValueError('Image transparency changed: '+str(source))
        data=destination.read_bytes()
        return dict(path=source.with_suffix('.webp').relative_to(ROOT).as_posix(),source=source.relative_to(ROOT).as_posix(),
                    source_bytes=len(before),bytes=len(data),width=im.width,height=im.height,sha256=sha(data),source_sha256=sha(before))

def rewrite_text(mapping):
    replacements=[]
    for p in ROOT.rglob('*'):
        if not p.is_file() or p.suffix.lower() not in TEXT or SKIP.intersection(p.relative_to(ROOT).parts):continue
        before=p.read_bytes();text=before.decode('utf-8');updated=text
        for old,new in mapping.items():
            # Resolve ordinary relative references from this document, and root-relative ones.
            import os
            for a,b in [(os.path.relpath(ROOT/old,p.parent),os.path.relpath(ROOT/new,p.parent)),('/'+old,'/'+new)]:
                for aa,bb in [(a,b),(urllib.parse.quote(a),urllib.parse.quote(b))]:
                    pattern=r'(?<![\w/.-])'+re.escape(aa)+r'(?![\w.-])'
                    updated=re.sub(pattern,lambda m:bb,updated)
            for prefix in ['https://hobdrive.github.io/hobdrive-docs/','http://hobdrive.com/docs/','https://hobdrive.com/docs/']:
                updated=updated.replace(prefix+old,prefix+new)
        if updated!=text:replacements.append((p,updated.encode('utf-8')))
    return replacements

def convert(report=None):
    previous=json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {'images':[]}
    known={r['path']:r for r in previous['images']};groups={};pending=[];records=[];mapping={}
    for p in assets():groups.setdefault(p.with_suffix('.webp'),[]).append(p)
    found=[]
    for target,sources in groups.items():
        incoming=[p for p in sources if p.suffix.lower()!='.webp']
        if len(incoming)>1:raise ValueError('Conflicting source images; choose one original for '+str(target))
        # A fresh capture may intentionally replace the approved image with the same stem.
        found.append(incoming[0] if incoming else sources[0])
    found.sort()
    with tempfile.TemporaryDirectory(prefix='hobdrive-webp-') as temporary:
        staged={}
        for index,p in enumerate(found):
            name=p.relative_to(ROOT).as_posix()
            if p.suffix.lower()=='.webp' and name in known and sha(p.read_bytes())==known[name]['sha256']:
                records.append(known[name]);continue
            if p.suffix.lower()=='.svg':raise ValueError('Rasterize SVG at its intended display size before WebP conversion: '+name)
            target=pathlib.Path(temporary)/f'{index}.webp';pending.append((str(p),str(target)));staged[name]=(p,target)
            mapping[name]=p.with_suffix('.webp').relative_to(ROOT).as_posix()
        with concurrent.futures.ProcessPoolExecutor(max_workers=2) as executor:
            for index,row in enumerate(executor.map(encode,pending),1):
                records.append(row)
                if index%12==0:print(f'Converted {index}/{len(pending)} images',flush=True)
        changes=rewrite_text(mapping)
        for source,target in staged.values():source.with_suffix('.webp').write_bytes(target.read_bytes())
        for p,data in changes:p.write_bytes(data)
        for source,target in staged.values():
            if source.suffix.lower()!='.webp':source.unlink()
    result=dict(version=1,format='WebP',quality=QUALITY,method=METHOD,lossless=False,images=sorted(records,key=lambda r:r['path']))
    MANIFEST.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    if report:report.write_text(json.dumps(dict(**result,rewritten_text_files=[str(p.relative_to(ROOT)) for p,_ in changes]),ensure_ascii=False,indent=2)+'\n')
    check()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['convert','check']);parser.add_argument('--report',type=pathlib.Path);args=parser.parse_args()
    try:check() if args.command=='check' else convert(args.report)
    except (ValueError,OSError) as error:parser.exit(1,str(error)+'\n')
