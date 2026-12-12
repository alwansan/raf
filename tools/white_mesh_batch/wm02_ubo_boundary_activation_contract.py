"""Source-free cross-layer check of the inert Case2 activation draft.

Drive actual collector/comparator/default census on existing authored fixtures,
then execute the exact proposed workflow guards. Never acquire original assets,
apply the patch, launch CI, or claim a new Android raster observation.
"""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
try:
    from tools.white_mesh_batch import wm02_ubo_boundary_sidecar as side
    from tools.white_mesh_batch import wm02_case2_texture_default_census as defaults
except ModuleNotFoundError:
    import wm02_ubo_boundary_sidecar as side
    import wm02_case2_texture_default_census as defaults

DRAFT = Path(__file__).with_name('raft-white-mesh-wm02-case2-ubo-boundary.draft.patch')


def guards(path):
    lines = path.read_text().splitlines()
    result = []
    for i, line in enumerate(lines):
        if line.startswith('+          python3 - ') and line.endswith("<<'PY'"):
            end = lines.index('+          PY', i + 1)
            assert all(x.startswith('+          ') for x in lines[i+1:end])
            result.append('\n'.join(x[11:] for x in lines[i+1:end])+'\n')
    assert len(result)==2
    for src in result:
        compile(src,'<draft guard>','exec')
    return result


def run_guard(src, receipt, expected):
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'receipt.json';f.write_text(json.dumps(receipt))
        r=subprocess.run([sys.executable,'-B','-',str(f)],input=src,text=True,capture_output=True,timeout=10)
        assert (r.returncode==0)==expected


def check(path=DRAFT):
    stage_guard, verify_guard=guards(path)
    # Capture actual successful collector and selected-comparison output from
    # the existing authored 31-route fixture; no reimplementation of output.
    staged=[]; compared=[]
    old_collect,old_compare=side.collect,side.compare_selected
    def collect(*args,**kwargs):
        result=old_collect(*args,**kwargs);staged.append(copy.deepcopy(args[-2]));return result
    def compare(*args,**kwargs):
        result=old_compare(*args,**kwargs);compared.append(copy.deepcopy(result));return result
    with patch.object(side,'collect',collect),patch.object(side,'compare_selected',compare):
        r=unittest.TestResult();side.Controls('test_collect_actual_occurrence_join').run(r)
        assert r.wasSuccessful() and len(staged)==len(compared)==1
    b=compared[0];t=defaults.census(*defaults.Controls().fixture());t['measurement_complete']=True
    # The historical 440 values are authored context for the guard, NOT
    # newly measured raster data. Only the nested audits are actual outputs.
    q=dict(actual_selected_ubo_boundary_audited=b['measurement_complete'],baseline_white_positions=440,
           candidate_black_positions=440,selected_route_audit=dict(uniform_metadata_audit=dict(ubo_layout_boundary=b,texture_default_audit=t)))
    run_guard(stage_guard,staged[0],True)
    run_guard(verify_guard,q,True)
    x=side.Controls();x.setUp()
    try:
        for row in x.records:
            for stage in row['stages'].values():stage['source_provenance']=None
        x.seal();incomplete=side.compare_selected(x.root,x.rp,2,('K3',),[x.ref(s) for s in side.STAGES])
        assert incomplete['measurement_complete'] and all(s['semantic_provenance_complete'] is False for s in incomplete['stages'])
        q2=copy.deepcopy(q);u=q2['selected_route_audit']['uniform_metadata_audit'];u['ubo_layout_boundary']=incomplete
        run_guard(verify_guard,q2,True)
        bad=x.ref('vert');bad['types']['T']['members'][0]['type']='double'
        unsupported=side.compare_selected(x.root,x.rp,2,('K3',),[bad,x.ref('frag')])
        assert not unsupported['measurement_complete']
        u['ubo_layout_boundary']=unsupported;q2['actual_selected_ubo_boundary_audited']=unsupported['measurement_complete']
        run_guard(verify_guard,q2,False)
    finally:x.doCleanups()
    return dict(collector_stage_guard=True,actual_audit_output_verify_guard=True,
                incomplete_provenance_explicitly_accepted=True,unsupported_layout_rejected=True,
                checks=4,authored_fixture_only=True,original_source_acquired=False,
                actual_workflow_executed=False,game_runtime=False,white_mesh_repair_verified=False,XAPK=False)


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]) if len(sys.argv)>1 else DRAFT),sort_keys=True))
