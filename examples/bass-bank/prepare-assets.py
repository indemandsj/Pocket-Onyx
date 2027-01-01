"""Recreate personal-use NAM and IR files from the exact original downloads."""
from pathlib import Path
import base64,copy, hashlib,json,re,struct,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent; OUT=HERE/'ready'
sys.path.insert(0,str(ROOT/'custom-fw/tools'))
import preset_bank_pc as P
P._js_setup()
# library order is permanent: user indices start at 20. 9/10 captures leaves one spare.
AMPS=[
('B15 U47','Ampeg B-15 Fliptop','Ampeg B15  U47.nam','rig'),
('Noble DI','Noble Bass Preamp','noble bass pre - bass 10_30 treble 9 low cut off.nam','di'),
('TH500','Aguilar Tone Hammer 500','Aguilar Tone Hammer 500.nam','head'),
('Motown DI','Acme Audio Motown D.I. WB-3','LEVEL_ 6.nam','di'),
('SVT 6x10','Ampeg SVT Classic with 6x10','Ampeg SVT - MD 421.nam','rig'),
('Little Mark','Mark Bass Little Mark','Mark Bass Little Mark Gain 6 Low 5,5 High 5 VLE Off.nam','head'),
('Rumble 100','Fender Rumble 100','Fender Rumble 100 - Low 5, Mid 5, High 5 - Default.nam','head'),
('GK MB500','GK Mb500','Gk_mb500_line_1.nam','head'),
('B15 Dual Mic','Ampeg B-15 Fliptop','Ampeg B15 Sum - U47 and M80.nam','rig')]
CABS=[
('Ampeg 410HLF','Ampeg SVT410HLF','Ampeg SVT410HLF (MD421 + F47).wav'),
('Eminence 115','1x15 AVLTech Eminence Legend KEL HM-2D','1x15 AVLTech Eminence Legend KEL HM-2D.wav'),
('Glock 210','Glockenklang DUO 2x10','Glockenklang DUO 2x10 d6x bal w horn.wav'),
('GK RBH 410','GK RBH 410','GK RBH 410 (SM57 + MD421).wav'),
('Glock 210 Edge','Glockenklang DUO 2x10','Glockenklang DUO 2x10 cap-edge d6x bal.wav'),
('Glock 210 Dark','Glockenklang DUO 2x10','Glockenklang DUO 2x10 left cap-edge d6x bal sm7b w horn.wav')]
OUT.mkdir(exist_ok=True)
expected=json.loads((OUT/'manifest.json').read_text())
# Use exact editor functions, serialize typed-array byte result explicitly.
runner=Path(P.TMP)/'convert.js'
runner.write_text("const c=require('./page.js'),fs=require('fs'); const x=JSON.parse(fs.readFileSync(0,'utf8'));let r=x.kind==='NAM'?c.namJson(new Uint8Array(Buffer.from(x.data,'base64')),x.name):c.wavToCab(new Uint8Array(Buffer.from(x.data,'base64')));if(r.error)throw Error(r.error);console.log(JSON.stringify({...r,bytes:Array.from(r.bytes)}));")
def convert(kind,raw,name):
    r=subprocess.run(['node',str(runner)],input=json.dumps(dict(kind=kind,data=base64.b64encode(raw).decode(),name=name)),text=True,capture_output=True)
    if r.returncode:raise ValueError(r.stderr)
    d=json.loads(r.stdout);return bytes(d.pop('bytes')),d
def original(archive,member):
    with zipfile.ZipFile(HERE/'downloads'/(archive+'.zip')) as z:return z.read(member)
manifest={'amp':[],'cab':[]}
for i,(name,archive,member,typ) in enumerate(AMPS):
    raw=original(archive,member); assert hashlib.sha256(raw).hexdigest()==expected['amp'][i]['original_sha256'], f'Unexpected original NAM: {member}'
    d=json.loads(raw)
    # B15 page explicitly states Amp + Cab and both microphones, but original
    # metadata can omit the flag. Set metadata for conversion only; no weights changed.
    if typ=='rig':
        for sub in d.get('config',{}).get('submodels',[]):
            sub['model'].setdefault('metadata',{})['gear_type']='amp+cab'
        d.setdefault('metadata',{})['gear_type']='amp+cab'
    blob,meta=convert('NAM',json.dumps(d).encode(),member)
    assert len(blob)==7504 and blob[:4]==b'WAVE' and bool(struct.unpack_from('<I',blob,12)[0]&1)==(typ=='rig')
    f=f'NAM{i+1:02d}_{name.replace(" ","_")}.bin';(OUT/f).write_bytes(blob)
    manifest['amp'].append(dict(index=i,name=name,source=archive,member=member,kind=typ,file=f,sha256=hashlib.sha256(blob).hexdigest(),original_sha256=hashlib.sha256(raw).hexdigest(),conversion=meta['how']))
for i,(name,archive,member) in enumerate(CABS):
    raw=original(archive,member); assert hashlib.sha256(raw).hexdigest()==expected['cab'][i]['original_sha256'], f'Unexpected original IR: {member}'
    blob,meta=convert('IR',raw,member)
    assert 64<=len(blob)<=4096 and len(blob)%4==0
    f=f'CAB{i+1:02d}_{name.replace(" ","_")}.q18';(OUT/f).write_bytes(blob)
    manifest['cab'].append(dict(index=i,name=name,source=archive,member=member,file=f,sha256=hashlib.sha256(blob).hexdigest(),original_sha256=hashlib.sha256(raw).hexdigest(),conversion=meta['how']))

for kind in ('amp','cab'):
    assert len(manifest[kind])==len(expected[kind])
    for got,want in zip(manifest[kind],expected[kind]):
        assert got==want, f'Conversion mismatch: {got["name"]}'
print('PASS: all 9 NAM and 6 IR assets reproduced with exact SHA-256 hashes. No hardware access.')
