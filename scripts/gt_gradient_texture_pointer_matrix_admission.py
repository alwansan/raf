"""Independent original texture matrix admission; distinguish tool-generated project metadata.

Do not replace input pins with post-editor values. Only the two authored
configuration files may be semantically equivalent; every script, private
input and original serialized asset/meta must remain byte-exact.
"""
import argparse
import json
import re
import tempfile
import unittest
from pathlib import Path
from scripts import gt_gradient_texture_pointer_matrix as matrix
from scripts import gt_gradient_texture_native_roundtrip as old
from scripts import gt_gradient_texture_payload_join as payload
from scripts.gt_zip2_payloads import fingerprint

need=old.need
CONFIG=("Packages/manifest.json","ProjectSettings/ProjectVersion.txt")
CODE=(old.EDITOR,old.WITNESS,matrix.MATRIX)
VERSION=b"m_EditorVersion: 2021.3.45f2\n"
MANIFEST=b'{"dependencies": {}}\n'

def unique(pairs):
    q={}
    for k,v in pairs:
        need(k not in q,"duplicate_config_key");q[k]=v
    return q

def manifest_exact(raw):
    try:
        return json.loads(raw.decode("utf8"),object_pairs_hook=unique)=={"dependencies":{}}
    except (ValueError,UnicodeError):return False

def version_exact(raw):
    return bool(re.fullmatch(rb"m_EditorVersion: 2021\.3\.45f2\r?\n(?:m_EditorVersionWithRevision: 2021\.3\.45f2 \([0-9a-f]{12}\)\r?\n)?",raw))

def config_equivalent(name,raw):
    if name==CONFIG[0]:return manifest_exact(raw)
    if name==CONFIG[1]:return version_exact(raw)
    return False

def pins_exact(p,pin):
    try:return list(fingerprint(p))==pin
    except (OSError,ValueError):return False

def classify_inputs(project,state):
    inputs=state["inputs"]
    need(set(inputs)==set(CODE+CONFIG),"staged_input_population")
    counts={"code_exact":0,"code_drift":0,"config_exact":0,"config_normalized":0,"config_unproved":0}
    rows=[]
    for name in CODE+CONFIG:
        p=project/name
        exact=pins_exact(p,inputs[name])
        if name in CODE:
            state_="code_exact" if exact else "code_drift"
        elif exact:state_="config_exact"
        else:
            # Verify the authored starting content, rather than accepting
            # an arbitrary post-editor configuration.
            before=MANIFEST if name==CONFIG[0] else VERSION
            need(inputs[name]==[len(before),old.sha(before)],"authored_config_pin")
            try:
                raw=old.read(p,65536)
                normalized=config_equivalent(name,raw)
            except (ValueError,OSError):normalized=False
            state_="config_normalized" if normalized else "config_unproved"
        counts[state_]+=1;rows.append({"slot":(CODE+CONFIG).index(name),"state":state_})
    return {"counts":counts,"rows":rows,"all_immutable_code_exact":counts["code_exact"]==3,
            "config_semantics_exact":counts["config_exact"]+counts["config_normalized"]==2,
            "all_original_staging_bytes_exact":counts["code_exact"]+counts["config_exact"]==5}

def verify(a):
    root=a.native_private;proj=a.stage
    p=old.jread(root/"texture-query.json");s=old.jread(root/"matrix-stage-state.json")
    need(s["run"]==p["runId"]==a.run,"run_identity")
    d=classify_inputs(proj,s)
    print("GT_GRADIENT_TEXTURE_MATRIX_INPUT_ADMISSION "+json.dumps(d,sort_keys=True))
    need(d["all_immutable_code_exact"] and d["config_semantics_exact"],"input_admission")
    need(all(pins_exact(root/k,v) for k,v in s["private"].items()),"private_drift")
    need(all(pins_exact(v,s["original"][k]) for k,v in (("asset",a.asset),("meta",a.meta),("query",a.query))),"original_gradient_drift")
    need({x.relative_to(proj).as_posix() for x in (proj/"Assets").rglob("*.cs")}==set(CODE),"script_population")
    need(not any((proj/"Assets").rglob("*.dll")),"dll_population")
    need(not any((proj/"Assets").glob("GTMatrixWitness*")) and not any((proj/"Assets").glob("GTExportedTexture*")) and not any((proj/"Assets").glob("GTTemporaryTexture*")),"temporary_population")
    e=old.jread(root/"texture-result.json")
    need(set(e)=={"runId","unityVersion","phase","bytes","mips",*old.FLAGS} and e["runId"]==a.run and e["unityVersion"]=="2021.3.45f2","editor_schema")
    need(e["phase"]==0 and e["bytes"]==old.SIZE and e["mips"]==1 and all(e[k] is True for k in old.FLAGS if k!="witnessReferenceExact") and e["witnessReferenceExact"] is False,"editor_replay")
    need(old.read(root/"editor-output-private",1024).decode().strip()==a.run,"guard")
    r=old.jread(root/"pointer-matrix-result.json")
    prior=old.jread(a.matrix_prior,1048576)
    need(prior["run"]==48047102722 and prior["conclusion"]=="failure" and prior["independent_failure"]=="project_input_drift" and prior["cleanup_pass"],"matrix_prior")
    need({k:v for k,v in r.items() if k!="runId"}==prior["observed"]["matrix"]["observed"],"exact_prior_matrix")
    progress=old.jread(root/"pointer-matrix-progress.json")
    need(progress=={"phase":0,"arm":2,"kind":2,"deletedGuidHistory":True},"transition_replay")
    q=matrix.analyze(r,p)
    need(q["native_importer_type_mismatch_observed"] and q["native_replay_exact"] and q["native_type2_resolved"] and q["original_type3_png_resolved"] and not q["original_type3_native_resolved"] and not q["png_type2_resolved"],"matrix_partition")
    q.update(original_gradient_input_unchanged=True,private_png_inputs_unchanged=True,exact_prior_matrix_replay=True,
             immutable_code_exact=True,configuration_admission=d,independent_native_saved_payload_exact=False,
             independent_native_saved_sampler_exact=False,independent_native_meta_exact=False,native_saved_check_phase=1)
    try:
        meta=payload.strict_yaml(old.read(proj/(old.NATIVE+".meta"),1048576))
        q["independent_native_meta_exact"]=bool(meta.get("guid")==p["guid"] and type(meta.get("NativeFormatImporter")) is dict and meta["NativeFormatImporter"].get("mainObjectFileID")==p["localId"])
        q["native_saved_check_phase"]=2
        doc=payload.native_doc(old.read(proj/old.NATIVE,2*old.SIZE+1048576),p["localId"])
        t=dict(m_Width=p["width"],m_Height=p["height"],m_TextureFormat=p["format"],m_MipCount=p["mips"],m_ImageCount=1,m_TextureDimension=2,m_CompleteImageSize=old.SIZE)
        q["native_saved_check_phase"]=3
        q["independent_native_saved_payload_exact"]=payload.native_compare(t,old.read(root/"texture.raw",old.SIZE),doc,[old.SIZE])["export_full_mip_chain_exact"]
        t["m_TextureSettings"]={k:p["filter" if v=="filterMode" else v] for k,v,_,_ in payload.SAMPLER};t["m_TextureSettings"]["m_MipBias"]=p["bias"]
        q["independent_native_saved_sampler_exact"]=payload.sampler(t,doc,native=True)==dict(sampler_fields_exact=6,sampler_fields_differ=0,sampler_fields_unproved=0)
        q["native_saved_check_phase"]=0
    except (ValueError,OSError,KeyError,TypeError):pass
    q["independent_native_saved_complete"]=all(q[k] for k in ("independent_native_saved_payload_exact","independent_native_saved_sampler_exact","independent_native_meta_exact"))
    return q

class Controls(unittest.TestCase):
    def test_manifest(self):self.assertTrue(manifest_exact(b'{ "dependencies": {} }'))
    def test_package_added(self):self.assertFalse(manifest_exact(b'{"dependencies":{"com.unity.modules.physics":"1.0.0"}}'))
    def test_duplicate(self):self.assertFalse(manifest_exact(b'{"dependencies":{},"dependencies":{}}'))
    def test_manifest_extra(self):self.assertFalse(manifest_exact(b'{"dependencies":{},"registry":"x"}'))
    def test_version(self):self.assertTrue(version_exact(VERSION))
    def test_revision(self):self.assertTrue(version_exact(VERSION+b"m_EditorVersionWithRevision: 2021.3.45f2 (012345abcdef)\n"))
    def test_wrong_version(self):self.assertFalse(version_exact(b"m_EditorVersion: 2022.3.45f2\n"))
    def test_extra_version(self):self.assertFalse(version_exact(VERSION+b"other: true\n"))
    def test_wrong_revision_version(self):self.assertFalse(version_exact(VERSION+b"m_EditorVersionWithRevision: 2021.3.44f1 (012345abcdef)\n"))
    def test_input_classification(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);pins={}
            for k in CODE+CONFIG:
                p=root/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(MANIFEST if k==CONFIG[0] else VERSION if k==CONFIG[1] else b"fixture");pins[k]=list(fingerprint(p))
            (root/CONFIG[1]).write_bytes(VERSION+b"m_EditorVersionWithRevision: 2021.3.45f2 (012345abcdef)\n")
            q=classify_inputs(root,{"inputs":pins});self.assertTrue(q["all_immutable_code_exact"] and q["config_semantics_exact"]);self.assertEqual(q["counts"]["config_normalized"],1)
            (root/CODE[0]).write_bytes(b"changed")
            self.assertFalse(classify_inputs(root,{"inputs":pins})["all_immutable_code_exact"])
            (root/CONFIG[0]).write_bytes(b'{"dependencies":{"x":"1"}}')
            self.assertFalse(classify_inputs(root,{"inputs":pins})["config_semantics_exact"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","verify"))
    for k in ("query","asset","meta","stage","native-private","matrix-prior","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=verify(a);old.dump(a.out,q);print("GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_GRADIENT_TEXTURE_MATRIX_ADMISSION_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
