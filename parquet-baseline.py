"""Open Parquet baseline: original complete rows in a binary column, exact bytes retained."""
import hashlib,json,os,statistics,subprocess,sys,time
from pathlib import Path
if len(sys.argv)>1 and sys.argv[1]=='phase':
    import pyarrow as pa
    import pyarrow.parquet as pq
    phase,source,target=sys.argv[2:5]
    original=Path(source).read_bytes() if phase=='encode' else None
    start=time.perf_counter();cpu=time.process_time()
    if phase=='encode':
        table=pa.table({'original_record_bytes':pa.array(original.splitlines(keepends=True),type=pa.binary())})
        pq.write_table(table,target,compression='zstd',compression_level=3,use_dictionary=False,write_statistics=True)
    else:
        table=pq.read_table(source);restored=b''.join(table.column(0).to_pylist());Path(target).write_bytes(restored)
    peak=int(next(l.split()[1] for l in Path('/proc/self/status').read_text().splitlines() if l.startswith('VmHWM:')))/1024
    print(json.dumps({'wallSeconds':time.perf_counter()-start,'cpuSeconds':time.process_time()-cpu,'peakProcessMiB':peak,'outputBytes':Path(target).stat().st_size}));sys.exit()
root=Path(sys.argv[1]);rows=[]
for dataset in ['co2-real','air-real']:
    for f in sorted((root/dataset).glob('test-*.bin')):
        runs={'encode':[],'decode':[]};packed=root/'baseline.parquet';restored=root/'baseline.restore';expected=hashlib.sha256(f.read_bytes()).hexdigest()
        for _ in range(3):
            for phase,source,target in [('encode',f,packed),('decode',packed,restored)]:
                runs[phase].append(json.loads(subprocess.check_output(['python3',__file__,'phase',phase,str(source),str(target)],text=True,timeout=240)))
            if hashlib.sha256(restored.read_bytes()).hexdigest()!=expected:raise ValueError('Parquet byte restore mismatch')
        rows.append({'dataset':dataset,'inputSha256':expected,'inputBytes':f.stat().st_size,'outputBytes':packed.stat().st_size,'verified':True,**{phase:{'medianWallSeconds':statistics.median(r['wallSeconds'] for r in rr),'peakProcessMiB':max(r['peakProcessMiB'] for r in rr),'runs':rr} for phase,rr in runs.items()}})
import pyarrow
Path(__file__).with_name('columnar-results.json').write_text(json.dumps({'metadata':{'pyarrow':pyarrow.__version__,'methodology':'Parquet zstd-3, dictionary disabled, one binary column of original complete CSV rows including line endings. Full row-byte replay, byte-exact SHA256 verification. Fresh process x 3; median elapsed includes transform, compression/write or read/decompression/full reconstruction/write; startup and imports excluded. Process VmHWM includes Python/Arrow. NOT a typed field-column benchmark, database query, or zero-copy claim; not directly comparable to SDK-only timer that excludes I/O.'},'rows':rows},indent=2)+'\n')
print('Verified 6 exact-byte Parquet file comparisons')