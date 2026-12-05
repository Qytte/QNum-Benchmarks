"""Public, read-only benchmark audit. Standard Python; no Qytte SDK required."""
import csv, hashlib, json, sys
from pathlib import Path
FILES=['runtime-results.json','expanded-results.json','real-extension-results.json']
LABELS={'telecom':'Telecommunications','agriculture':'Agriculture & environment','retail':'Retail & commerce','insurance':'Insurance & actuarial','science':'Scientific research','aiops':'AI operations','construction':'Construction & infrastructure','grid':'Energy & utilities','co2-real':'Carbon-emissions records','air-real':'Air-quality sensors','market-real':'Market records','energy-real':'Household energy'}
def batch(rows):
    profiles={p['id']:p['bytes'] for r in rows for p in r['requiredProfiles']}
    return {'inputBytes':sum(r['inputBytes'] for r in rows),'outputBytes':sum(r['outputBytes'] for r in rows),'profileBytes':sum(profiles.values()),'encodeMBs':sum(r['inputBytes'] for r in rows)/sum(r['encode']['medianWallSeconds'] for r in rows)/1e6,'decodeMBs':sum(r['inputBytes'] for r in rows)/sum(r['decode']['medianWallSeconds'] for r in rows)/1e6,'encodePeakMiB':max(r['encode']['peakProcessMiB'] for r in rows),'decodePeakMiB':max(r['decode']['peakProcessMiB'] for r in rows)}
def summary(directory):
    studies=[json.loads((directory/f).read_text()) for f in FILES];results=[]
    for filename,study in zip(FILES,studies):
        rows=study['rows']
        for dataset,codec,level,mode in sorted({(r['dataset'],r['codec'],r['level'],r['mode']) for r in rows}):
            base=[r for r in rows if (r['dataset'],r['codec'],r['level'],r['mode'])==(dataset,codec,level,'plain')]
            selected=[r for r in rows if (r['dataset'],r['codec'],r['level'],r['mode'])==(dataset,codec,level,mode)]
            b=batch(selected);p=batch(base)
            results.append({'study':filename,'dataset':dataset,'kind':selected[0]['kind'],'codec':codec,'level':level,'mode':mode,'files':len(selected),**b,'streamSaving':100*(1-b['outputBytes']/p['outputBytes']),'netSaving':100*(1-(b['outputBytes']+b['profileBytes'])/p['outputBytes'])})
    return studies,results
def verify(directory):
    manifest=directory/'SHA256SUMS.txt'
    if manifest.exists():
        for line in manifest.read_text().splitlines():
            digest,name=line.split('  ',1)
            if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=digest:raise ValueError('Checksum mismatch: '+name)
    studies,results=summary(directory)
    count=0
    for study in studies:
        rows=study['rows'];lookup={(r['dataset'],r['codec'],r['level'],r['mode'],r['inputSha256']):r for r in rows}
        for d in study['corpus']['datasets']:
            train={f['sha256'] for f in d['train']};test={f['sha256'] for f in d['test']}
            if train&test:raise ValueError('Training/test overlap')
            for kind in ['plainProfile','numericProfile']:
                if kind in d and set(d[kind]['trainingHashes'])!=train:raise ValueError('Training provenance mismatch')
        for r in rows:
            if not r['verified'] or len(r['encode']['runs'])!=3 or len(r['decode']['runs'])!=3:raise ValueError('Missing verification/repetition')
            if r['mode'] in ['qnum','combined']:
                base=lookup[(r['dataset'],r['codec'],r['level'],'plain' if r['mode']=='qnum' else 'smart',r['inputSha256'])]
                if r['outputBytes']>base['outputBytes']:raise ValueError('Complete-stream regression')
            count+=1
    return count
def report(directory):
    studies,results=summary(directory)
    lines=['# QNum benchmark results — expanded release','',f"**{sum(len(s['rows']) for s in studies):,} native configurations; three byte-exact repetitions per encode and restore phase.** Eight additional generated sectors and two additional real public datasets extend the original native study; frozen records remain separate.",'','## Measured highlights','', '| Workload | Evidence | Level | QNum complete-file saving | Encode MB/s | Restore MB/s | Encode peak MiB |','|---|---|---:|---:|---:|---:|---:|']
    featured=[r for r in results if r['codec']=='zstd' and r['level']==3 and r['mode']=='qnum' and r['dataset'] in LABELS]
    for r in featured:
        lines.append(f"| {LABELS[r['dataset']]} | {r['kind']} | 3 | {r['netSaving']:.2f}% | {r['encodeMBs']:.2f} | {r['decodeMBs']:.2f} | {r['encodePeakMiB']:.2f} |")
    lines+=['','Same-codec, same-level plain QSTR baseline; complete files, not transform-only streams. QNum rows require no profile. These highlights select numeric-rich workloads; full measurements below include ties and net losses. Generated layouts are not actual company traffic.','', '## Complete native tables (all modes, including controls)','', '| Study / dataset | Codec | Level | Mode | Files | Stream saving % | Profile bytes | Net saving % | Encode MB/s | Restore MB/s | Encode peak MiB | Restore peak MiB |','|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in results:
        lines.append(f"| {r['study'].replace('-results.json','')} / {r['dataset']} | {r['codec']} | {r['level']} | {r['mode']} | {r['files']} | {r['streamSaving']:.2f} | {r['profileBytes']} | {r['netSaving']:.2f} | {r['encodeMBs']:.2f} | {r['decodeMBs']:.2f} | {r['encodePeakMiB']:.2f} | {r['decodePeakMiB']:.2f} |")
    host=json.loads((directory/'host-results.json').read_text())
    lines+=['','## Node and Python application measurements','', '| Dataset | Host | Phase | MB/s | p50 ms | p95 ms | p99 ms | Peak process MiB |','|---|---|---|---:|---:|---:|---:|---|']
    for r in host['application']:
        peaks=f"Node {max(x['peakProcessMiB'] for x in r['runs']):.2f}" if r['host']=='node' else f"Python {max(x['pythonPeakProcessMiB'] for x in r['runs']):.2f}; child Node {max(x['nodePeakProcessMiB'] for x in r['runs']):.2f} (separate peaks)"
        lines.append(f"| {r['dataset']} | {r['host']} | {r['phase']} | {r['MBs']:.2f} | {r['p50Ms']:.2f} | {r['p95Ms']:.2f} | {r['p99Ms']:.2f} | {peaks} |")
    lines+=['',host['metadata']['scope'],'','## Training resources','', '| Dataset | Training time s | CPU s | Node peak MiB |','|---|---:|---:|---:|']
    for r in host['training']:lines.append(f"| {r['dataset']} | {r['medianWallSeconds']:.4f} | {r['medianCpuSeconds']:.4f} | {r['peakProcessMiB']:.2f} |")
    lines+=['','## Bounded concurrent end-to-end operation','', '| Workers | Verified round trips | Total seconds | Input MB/s | p50 ms | p95 ms | p99 ms | Peak per process MiB |','|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in host['concurrency']:lines.append(f"| {r['workers']} | {r['roundTrips']} | {r['elapsedSeconds']:.3f} | {r['roundTripInputMBs']:.2f} | {r['p50Ms']:.2f} | {r['p95Ms']:.2f} | {r['p99Ms']:.2f} | {r['peakProcessMiB']:.2f} |")
    columnar=json.loads((directory/'columnar-results.json').read_text())
    lines+=['','## Exact-byte Parquet row archive baseline','',columnar['metadata']['methodology'],'','| Dataset | Original bytes | Parquet bytes | QNum / level 3 bytes | QNum smaller than Parquet % |','|---|---:|---:|---:|---:|']
    for dataset in ['co2-real','air-real']:
        selected=[r for r in columnar['rows'] if r['dataset']==dataset];p=sum(r['outputBytes'] for r in selected);q=next(r for r in results if r['dataset']==dataset and r['mode']=='qnum' and r['codec']=='zstd' and r['level']==3)
        lines.append(f"| {dataset} | {q['inputBytes']} | {p} | {q['outputBytes']} | {100*(1-q['outputBytes']/p):.2f}% |")
    lines+=['','| Parquet dataset | Transform + write MB/s | Full replay + write MB/s | Encode process peak MiB | Restore process peak MiB |','|---|---:|---:|---:|---:|']
    for dataset in ['co2-real','air-real']:
        selected=[r for r in columnar['rows'] if r['dataset']==dataset];n=sum(r['inputBytes'] for r in selected)
        encode=n/sum(r['encode']['medianWallSeconds'] for r in selected)/1e6;decode=n/sum(r['decode']['medianWallSeconds'] for r in selected)/1e6
        lines.append(f"| {dataset} | {encode:.2f} | {decode:.2f} | {max(r['encode']['peakProcessMiB'] for r in selected):.2f} | {max(r['decode']['peakProcessMiB'] for r in selected):.2f} |")
    lines+=['','## Measurement boundaries','', '- No speed superiority is claimed against other codecs. Native speeds are SDK-only timing; application and Parquet timers have different boundaries.', '- Net storage includes each actually required profile once within each dataset/settings/mode batch. Percentages from QNum and Smart Builder must not be added. Frozen studies were measured in separate sittings; do not pool their timings into a single-host aggregate.', '- Small-file process RAM is not a constant budget: original energy scaling includes 8 and 32 MiB input files. See full tables and raw measurements.', '- Bounded concurrency is a short test, not a multi-hour stability claim. Real deployment soak, buffering/network/disk, profile drift over time and typed database field queries require a defined customer workload; kdb+ needs a licensed installation.', '- Every native output was restored and SHA-256 checked during measurement. Public audit checks recorded results and accounting; rerunning the proprietary SDK requires a licensed private kit.','']
    return '\n'.join(lines)
if __name__=='__main__':
    directory=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
    count=verify(directory);studies,rows=summary(directory)
    if '--write' in sys.argv:
        (directory/'BENCHMARK-RESULTS.md').write_text(report(directory))
        with (directory/'summary.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(f'PASS: {count:,} recorded native configurations; repetition, training provenance, complete-stream fallback and available checksums verified. This is a data audit, not a new codec run.')