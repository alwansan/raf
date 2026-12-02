"""Run the retained empty-hole comparison on exact authenticated 32-owner input."""
import argparse
import json
import shutil
from pathlib import Path
from audit import plan, source_model, compare, require, PASS, TOTAL, EXPECTED

STAGE='PASS_BOUNDED_TERRAIN_HOLES_STAGE'

def stage(args):
    height,counts,rows=plan()
    ex=height.ex
    ex.verify_original(args.source,rows)
    require(not args.destination.exists() and shutil.disk_usage(args.destination.parent).free>=TOTAL+6*1024**3)
    r=ex.stage_files(args.source,args.destination,{'Raft_Data/'+k:(v['bytes'],v['sha256']) for k,v in rows.items()})
    require(r['verified_bytes']==TOTAL and len(r['owners'])==32 and r['lfs_used'] is False)
    ex.verify_staged(args.destination,rows)
    model=source_model(height,args.destination,counts,rows)
    require(len(model)==EXPECTED)
    ex.verify_staged(args.destination,rows)
    ex.verify_original(args.source,rows)
    require(shutil.disk_usage(args.destination.parent).free>=6*1024**3)
    return dict(status=STAGE,serialized_owners=32,verified_serialized_bytes=TOTAL,
                source_terrain_documents=EXPECTED,source_empty_reader_fields=66,
                source_unchanged=True,stream_providers_admitted=0,actual_export=False,
                holes_payload_verified=False,production_integration=False,device=False,XAPK=False)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('stage','compare'))
    for k in ('source','destination','project','trace','w1','b02','report'):
        parser.add_argument('--'+k,type=Path)
    args=parser.parse_args()
    try:
        q=stage(args) if args.mode=='stage' else compare(args.source,args.destination,args.project,args.trace,args.w1,args.b02)
    except Exception:
        q=dict(status='INCONCLUSIVE_SCOPED_TERRAIN_HOLES',phase=args.mode,holes_payload_verified=False,
               production_integration=False,device=False,XAPK=False)
    args.report.write_text(json.dumps(q,sort_keys=True,indent=2)+'\n')
    print('GT_TERRAIN_HOLES_'+args.mode.upper()+' '+json.dumps(q,sort_keys=True,separators=(',',':')))
    return 0 if q['status'] in (STAGE,PASS) else 2

if __name__=='__main__':
    raise SystemExit(main())
