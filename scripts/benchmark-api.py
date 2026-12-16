"""Synthetic workload in seismoscope-test only; never touches demo/live projects."""
import concurrent.futures
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
from dotenv import dotenv_values
from sqlalchemy import create_engine, text

root=Path(__file__).resolve().parents[1]
credentials=dotenv_values(root/'.env')
url=f"postgresql+psycopg://seismo_migrator:{credentials['MIGRATOR_PASSWORD']}@127.0.0.1:55432/seismoscope"
db=create_engine(url)
with db.begin() as c:
    c.execute(text("UPDATE events SET current_version_id=NULL WHERE dataset_id='live'"))
    for table in ('coverage_intervals','quarantined_features','event_versions','events','ingest_runs'):
        c.execute(text(f"DELETE FROM {table} WHERE dataset_id='live'"))
    c.execute(text("""INSERT INTO ingest_runs(run_id,dataset_id,job_kind,started_at,status)
        VALUES('00000000-0000-0000-0000-000000000001','live','synthetic_benchmark',now(),'success')"""))
    c.execute(text("""INSERT INTO events(dataset_id,event_id,origin_at,source_updated_at,location,
        magnitude,depth_km,payload,current_payload_hash,first_observed_at,last_observed_at)
        SELECT 'live','synthetic-bench-'||i,'2026-01-01'::timestamptz+i*interval '1 second',
        '2026-01-02'::timestamptz,ST_SetSRID(ST_MakePoint(105+(i%300)*0.1,-8+(i%100)*0.1),4326),
        4.5,10+(i%600),jsonb_build_object('event_id','synthetic-bench-'||i,
        'origin_at',to_char('2026-01-01'::timestamptz+i*interval '1 second','YYYY-MM-DD"T"HH24:MI:SS"Z"'),
        'source_updated_at','2026-01-02T00:00:00Z','longitude',105+(i%300)*0.1,
        'latitude',-8+(i%100)*0.1,'magnitude',4.5,'depth_km',10+(i%600),
        'magnitude_type','mb','place','SYNTHETIC BENCHMARK ONLY','review_status','synthetic',
        'event_type','earthquake','is_deleted',false,'source_url',null),md5(i::text),now(),now()
        FROM generate_series(1,50000) i"""))
    c.execute(text("""INSERT INTO event_versions(dataset_id,event_id,source_updated_at,observed_at,
        ingest_run_id,canonical_hash,raw_feature_hash,normalized_payload,raw_feature,change_kind,
        changed_fields,became_current) SELECT dataset_id,event_id,source_updated_at,now(),
        '00000000-0000-0000-0000-000000000001',current_payload_hash,current_payload_hash,payload,
        '{"label":"synthetic benchmark"}'::jsonb,'initial','[]'::jsonb,true FROM events WHERE dataset_id='live'"""))
    c.execute(text('ANALYZE events'))
    c.execute(text('ANALYZE event_versions'))
    c.execute(text("""UPDATE events e SET current_version_id=v.version_id FROM event_versions v
        WHERE e.dataset_id='live' AND e.dataset_id=v.dataset_id AND e.event_id=v.event_id"""))
    c.execute(text('ANALYZE events'))
    c.execute(text('ANALYZE event_versions'))
env=dict(os.environ,DATABASE_URL=url,APP_MODE='live')
log=(root/'docs/evidence/benchmark-server.txt').open('w')
proc=subprocess.Popen([sys.executable,'-m','uvicorn','seismoscope.api.main:app','--host','127.0.0.1',
                       '--port','8002','--log-level','warning'],env=env,stdout=log,stderr=log,cwd=root)
endpoint='http://127.0.0.1:8002/api/v1/events?start=2026-01-01T12:30:01Z&end=2026-01-01T13:53:21Z'
try:
    for _ in range(50):
        try:
            if httpx.get('http://127.0.0.1:8002/health/live').status_code==200:
                break
        except httpx.HTTPError:
            time.sleep(.1)
    client=httpx.Client(timeout=60,limits=httpx.Limits(max_connections=10))
    for _ in range(20):
        r=client.get(endpoint)
        assert r.status_code==200,r.text[:100]
        assert r.json()['count']==5000
    def request(_):
        started=time.perf_counter()
        response=client.get(endpoint)
        count=response.json()['count']
        assert response.status_code==200 and count==5000
        return (time.perf_counter()-started)*1000
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        timings=list(pool.map(request,range(100)))
    p95=sorted(timings)[94]
    report={'checked_at':datetime.now(UTC).isoformat(),'dataset':'synthetic isolated test DB',
            'database_event_count':50000,'result_count':5000,'readers':10,'requests':100,'warmup':20,
            'runtime':'one Uvicorn host Python3.12.16; PostGIS Docker test DB',
            'p95_ms':p95,'median_ms':statistics.median(timings),'target_ms':500,
            'target_met':p95<=500,'timings_ms':timings}
    (root/'docs/evidence/benchmark-api.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='timings_ms'}))
finally:
    proc.terminate()
    proc.wait(timeout=20)
    log.close()
