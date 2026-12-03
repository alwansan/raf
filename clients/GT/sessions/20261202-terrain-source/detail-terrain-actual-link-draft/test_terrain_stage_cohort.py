"""Full-size synthetic cohort for the private staging contract, no original data."""
import json,tempfile,unittest
from pathlib import Path
from detail_ordered_comparator import COLORS,CHANNELS,FLOATS,INTS,documents
from detail_pointer_transaction import plan_cohort
from detail_preload_order import compare_cohort
from terrain_stage_contract import stage,verify_private

def fixture():
    owners=[('fixture_terrain',i+1) for i in range(33)]
    keys=[('fixture_texture',i+100) for i in range(13)]
    terrain={k:(f'{i+100:032x}',i+1,2) for i,k in enumerate(owners)}
    textures={k:(f'{i+200:032x}',2800000,3) for i,k in enumerate(keys)}
    selected=set(keys[:6]);rows={k:[] for k in owners}
    for i in range(196):
        k=owners[i%27];t=keys[i%6] if i<145 else keys[6+(i-145)%7]
        d={k:0.5 for k in FLOATS};d.update({k:0 for k in INTS})
        d.update({k:{c:0.5 for c in CHANNELS} for k in COLORS})
        d.update(prototype=None,prototypeTexture=t);rows[k].append(d)
    def ptr(t):return '{fileID: 2800000, guid: '+textures[t][0]+', type: 3}'
    preload={k:tuple(x['prototypeTexture'] for x in v) for k,v in rows.items()}
    files={}
    for i,k in enumerate(owners):
        s=f'%YAML 1.1\n--- !u!156 &{i+1}\nTerrainData:\n  m_DetailDatabase:\n'
        s+='    m_DetailPrototypes:'+('\n' if rows[k] else ' []\n')
        for d in rows[k]:
            s+='    - serializedVersion: 2\n'
            for f in COLORS:s+='      '+f+': {a: 0.5, b: 0.5, g: 0.5, r: 0.5}\n'
            for f in FLOATS:s+='      '+f+': 0.5\n'
            for f in INTS:s+='      '+f+': 0\n'
            s+='      prototype: {fileID: 0}\n      prototypeTexture: '+ptr(d['prototypeTexture'])+'\n'
        s+='    m_PreloadTextureAtlasData:'+('\n' if preload[k] else ' []\n')
        for t in preload[k]:s+='    - '+ptr(t)+'\n'
        s+='  m_Other: {fileID: 7, guid: '+('f'*32)+', type: 2}\n'
        files[f'fixture/{i:02d}.asset']=(s.encode(),{k})
    docs=list(rows.items());original,n=documents(docs)
    plans,_,_=plan_cohort(files,docs,terrain,textures,selected)
    dual,q=compare_cohort(files,plans,preload,original,terrain,textures,selected)
    for p in dual.values():p['terrain_meta']=b'authored meta fixture'
    # Opaque test-only bytes: the production adapter separately admits
    # PNG/meta and complete compressed source layout before using stage().
    pairs={k:(b'authored PNG fixture',b'authored meta fixture') for k in keys}
    chains={k:(b'authored raw fixture',{'filter_mode':1},256,256,9 if i<3 else 8,12,True)
            for i,k in enumerate(keys[:6])}
    return files,dual,original,preload,terrain,textures,selected,pairs,chains
RUN='1-1-'+'a'*40
class FullCohort(unittest.TestCase):
    def test_full_33_13_196_290_and_private_roundtrip(self):
        data=fixture()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'private'
            q=stage(p,RUN,*data)
            self.assertEqual(q['private_blobs'],131)
            self.assertEqual(q['dual_type_tokens'],290)
            self.assertEqual(q['prototype_rows'],196)
            self.assertEqual(q['preload_rows'],196)
            self.assertEqual(q['non_detail_reference_states']['external_outside_scope'],33)
            self.assertEqual(q['outside_guid_count'],1)
            self.assertEqual(q['non_detail_reference_states']['null'],196)
            self.assertFalse(q['original_assets_in_Unity_Assets'])
            self.assertFalse(q['full_dependency_closure_proven'])
            self.assertNotIn('fixture_terrain',str(q))
            cfg=json.loads((p/'input.json').read_text())
            self.assertTrue(verify_private(p,cfg))
            self.assertEqual(len(cfg['terrains']),33);self.assertEqual(len(cfg['textures']),13)
            self.assertEqual(sum(x['selected'] for x in cfg['textures']),6)
            self.assertTrue(all(x['prototype_indices']==x['preload_indices'] for x in cfg['terrains']))
            self.assertEqual(sum(len(x['prototype_indices'])==0 for x in cfg['terrains']),6)
    def test_no_stage_on_corrupted_patch(self):
        data=fixture();plan=next(iter(data[1].values()))
        plan['after']=b'X'+plan['after'][1:]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'private'
            with self.assertRaises(ValueError):stage(p,RUN,*data)
            self.assertFalse(p.exists())
if __name__=='__main__':unittest.main()
