#!/usr/bin/env python3
"""Losslessly encode PDF RGB/gray image streams with PNG row predictors.

No resizing, quantization, alpha changes, JPEG conversion or page re-rendering.
The PDF's original ICC color spaces, text, links and page geometry are retained.
Requires Pillow, pypdf and oxipng. Usage: INPUT.pdf OUTPUT.pdf OXIPNG
"""
import hashlib,io,json,pathlib,struct,subprocess,sys,tempfile
from PIL import Image
from pypdf import PdfReader,PdfWriter
from pypdf.generic import DictionaryObject,NameObject,NumberObject

def images(reader):
    found={}
    def visit(resources):
        resources=resources.get_object() if hasattr(resources,'get_object') else resources
        for name,ref in resources.get('/XObject',{}).items():
            key=(ref.idnum,ref.generation);obj=ref.get_object()
            if key in found:continue
            if obj.get('/Subtype')=='/Image':found[key]=obj
            elif obj.get('/Subtype')=='/Form':visit(obj.get('/Resources',{}))
    for page in reader.pages:visit(page.get('/Resources',{}))
    return found

def fingerprint(reader):
    rows=[]
    for obj in images(reader).values():
        rows.append((int(obj['/Width']),int(obj['/Height']),int(obj.get('/BitsPerComponent',0)),hashlib.sha256(obj.get_data()).hexdigest()))
    return sorted(rows)

def idat(data):
    assert data[:8]==b'\x89PNG\r\n\x1a\n'
    pos=8;parts=[]
    while pos<len(data):
        size=struct.unpack_from('>I',data,pos)[0];kind=data[pos+4:pos+8]
        if kind==b'IDAT':parts.append(data[pos+8:pos+8+size])
        pos+=size+12
    return b''.join(parts)

def optimize(source,destination,oxipng):
    source=pathlib.Path(source);destination=pathlib.Path(destination)
    reader=PdfReader(source);before=fingerprint(reader);writer=PdfWriter(clone_from=reader)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='hobdrive-pdf-images-') as temporary:
        for index,obj in enumerate(writer._objects):
            if not isinstance(obj,DictionaryObject) or obj.get('/Subtype')!='/Image':continue
            if obj.get('/Filter')!='/FlateDecode' or obj.get('/BitsPerComponent')!=8 or obj.get('/ImageMask') or '/Decode' in obj:continue
            space=obj.get('/ColorSpace');channels=0
            if space=='/DeviceRGB':channels=3
            elif space=='/DeviceGray':channels=1
            elif isinstance(space,list) and space[0]=='/ICCBased':channels=int(space[1].get_object()['/N'])
            if channels not in (1,3):continue
            width=int(obj['/Width']);height=int(obj['/Height']);raw=obj.get_data()
            if len(raw)!=width*height*channels:continue
            path=pathlib.Path(temporary)/f'image-{index}.png'
            im=Image.frombytes('RGB' if channels==3 else 'L',(width,height),raw)
            im.save(path,format='PNG',compress_level=9)
            subprocess.run([str(oxipng),'-o','4','--nx','--threads','1',str(path)],check=True,stdout=subprocess.DEVNULL)
            data=path.read_bytes();assert data[24]==8 and data[25]==(2 if channels==3 else 0)
            candidate=idat(data);old=len(obj._data)
            if len(candidate)<old:
                obj._data=candidate
                obj[NameObject('/DecodeParms')]=DictionaryObject({NameObject('/Predictor'):NumberObject(15),NameObject('/Colors'):NumberObject(channels),NameObject('/BitsPerComponent'):NumberObject(8),NameObject('/Columns'):NumberObject(width)})
            rows.append(dict(object=index+1,width=width,height=height,before=old,after=len(obj._data),pixel_sha256=hashlib.sha256(raw).hexdigest()))
            print(source.name,index+1,old,'->',len(obj._data),flush=True)
    destination.parent.mkdir(parents=True,exist_ok=True)
    writer.write(destination)
    result=PdfReader(destination)
    assert fingerprint(result)==before,'Decoded image bytes changed'
    assert len(result.pages)==len(reader.pages)
    for a,b in zip(reader.pages,result.pages):
        assert a.extract_text()==b.extract_text(),'Text changed'
        assert a.mediabox==b.mediabox and a.cropbox==b.cropbox,'Page geometry changed'
    summary=dict(source=str(source),destination=str(destination),before=source.stat().st_size,after=destination.stat().st_size,
                 pages=len(reader.pages),image_bytes_unchanged=True,text_and_geometry_unchanged=True,images=rows)
    destination.with_suffix('.optimization.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k!='images'}),flush=True)

if __name__=='__main__':optimize(*sys.argv[1:])
