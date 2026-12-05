"""Additional deterministic numeric layouts. No customer or proprietary source data."""
import json, random, hashlib, sys
from pathlib import Path
root=Path(sys.argv[1]); root.mkdir(parents=True,exist_ok=True)
sectors=['telecom','agriculture','retail','insurance','science','aiops','construction','grid']
manifest={'datasets':[], 'generator':'Python random.Random; seed 20261203 + sector index * 100 + file index; JSONL; minimum byte targets', 'sourceArchives':[]}
def generate(sector,seed,size):
    rng=random.Random(seed); out=bytearray(); i=0
    while len(out)<size:
        t=1735689600000+i*1000; n=rng.randrange(10000)
        records={
            'telecom':{'ts':t,'cell':i%32,'rx_bytes':1000000+i*1200+n,'tx_bytes':200000+i*300,'rsrp':-95+n%15,'users':80+n%30},
            'agriculture':{'ts':t,'site':i%16,'soil_moisture':round(35+n%200/100,2),'temperature':round(18+n%100/100,2),'rain_mm':round(n%20/100,2),'irrigation_l':i*5},
            'retail':{'ts':t,'store':i%20,'sku':i%128,'price':round(10+n%2000/100,2),'stock':500-i%400,'sold':i%8,'revenue':round(i*12.5,2)},
            'insurance':{'ts':t,'policy':i%256,'premium':round(200+n%10000/100,2),'reserve':round(50000+i*1.25,2),'claim':round(n%3000/100,2),'exposure_days':i%365},
            'science':{'ts':t,'instrument':i%8,'wavelength_nm':round(400+i%2000/10,1),'intensity':round(n/10000,4),'temperature':round(22+n%30/100,2),'count':100000+i*10},
            'aiops':{'ts':t,'model':i%4,'input_tokens':1000+n%200,'output_tokens':100+n%50,'latency_ms':round(80+n%200/10,1),'score':round(0.8+n%100/1000,3),'requests':i},
            'construction':{'ts':t,'asset':i%24,'strain':round(n%100/10000,4),'vibration':round(n%200/1000,3),'temperature':round(20+n%100/100,2),'displacement_mm':round(i/10000,4)},
            'grid':{'ts':t,'meter':i%32,'energy_kwh':round(10000+i*0.015,3),'voltage':round(230+n%100/100,2),'current':round(10+n%200/100,2),'frequency':round(50+n%10/100,2)},
        }
        out.extend((json.dumps(records[sector],separators=(',',':'))+'\n').encode()); i+=1
    return bytes(out)
for k,sector in enumerate(sectors):
    folder=root/sector; folder.mkdir(exist_ok=True)
    def save(prefix,count,size,start):
        entries=[]
        for i in range(count):
            b=generate(sector,20261203+k*100+start+i,size); p=folder/f'{prefix}-{i}.bin'; p.write_bytes(b)
            entries.append({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
        return entries
    manifest['datasets'].append({'name':sector,'kind':'generated','source':'Deterministic synthetic numeric JSONL; not actual industry traffic','train':save('train',2,16384,0),'test':save('test',3,262144,10)})
(root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Prepared eight additional sectors, 24 held-out test files and 16 training files.')