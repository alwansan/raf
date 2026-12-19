"""Recover four exact single-route water programs. No exported project mutation."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader
from tools.gt_skybox_shader_wrapper import wrapper
from tools.gt_skybox_compiler_control.control import decode_bundle

# Original Shader48 object fingerprints, then the authored property population.
TARGETS = {
    853: ("547f597cb8fc29e0bf24d0d0ff7fe8e82d67b4397476ab12567eb41a846a84a0", 0),
    855: ("3f8dbb7b3176b001d9a2c94460e958c21de37f71992f2d5e9917337c498fd1fe", 2),
    884: ("4e5cc30861d3fc02365d63e966fca59b27f5f4722bd7bf4c4fceb514fad403de", 10),
    887: ("e0a268ebf7de10686788c2e19f829fd7977c40b0df1768b736f12f077aeec9f2", 3),
}
OWNER = "87493249f1adfc0c5eb8b82e4e199e208cd2c95eabe9796cab82116c4838595c"

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def source(obj, number):
    digest, count = TARGETS[number]
    need(obj.type.name == "Shader" and obj.path_id == number and
         hashlib.sha256(obj.get_raw_data()).hexdigest() == digest, "object_identity")
    tree = obj.read_typetree()
    parsed = tree["m_ParsedForm"]
    need(len(parsed["m_PropInfo"]["m_Props"]) == count, "property_count")
    need(len(parsed["m_SubShaders"]) == 1 and
         len(parsed["m_SubShaders"][0]["m_Passes"]) == 1, "pass_count")
    return tree

def failure(err):
    text = str(err)
    return text if re.fullmatch(r"[a-z0-9_]{1,90}", text) else type(err).__name__

def build_one(tree, private):
    private.mkdir(mode=0o700)
    report = {}
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            shader = wrapper.build(tree, private, report)
        proof = report["final_wrapper_validation"]
        need(proof["entrypoints"] == 2 and report["translated_original_programs"] == 2
             and proof["fragment_outputs"] > 0 and proof["mesh_inputs"] > 0,
             "original_program_proof")
        need("DummyShaderTextExporter" not in shader and shader.count("HLSLPROGRAM") == 1,
             "program_population")
        return shader, proof
    except Exception as err:
        print("WATER_RECOVERY_BLOCKED", private.name, report.get("phase","init"),failure(err),flush=True)
        raise

def stage(owner, project):
    with owner.open("rb") as f:
        need(hashlib.file_digest(f,"sha256").hexdigest()==OWNER,"owner_sha")
        f.seek(0)
        data=SerializedFile(EndianBinaryReader(f))
        need(str(data.unity_version)=="2021.3.45f2","version")
        rows=[]
        for number, (_, count) in TARGETS.items():
            tree=source(data.objects[number],number)
            try:
                shader, proof=build_one(tree,project/("input%d"%number))
            except Exception:
                continue
            path="Assets/w%d.shader"%number
            raw=shader.encode("utf-8")
            (project/path).write_bytes(raw)
            rows.append(dict(path=path,id=number,properties=count,sha=hashlib.sha256(raw).hexdigest(),
                             name=tree["m_ParsedForm"]["m_Name"]))
            print("WATER_HOST_VALIDATED",number,json.dumps(proof,sort_keys=True),flush=True)
        (project/"request.json").write_text(json.dumps(dict(rows=rows)))
        print("WATER_STAGE",len(rows),"of",len(TARGETS),flush=True)
        need(rows,"no_admitted_programs")

def verify(project,decoder):
    rows=json.loads((project/"request.json").read_text())["rows"]
    need(len({r["id"] for r in rows})==len(rows),"duplicate_source")
    verified=[]
    for row in rows:
        number=row["id"]
        need(row["properties"]==TARGETS[number][1] and row["path"]=="Assets/w%d.shader"%number and
             hashlib.sha256((project/row["path"]).read_bytes()).hexdigest()==row["sha"],"asset_drift")
        try:
            proof=decode_bundle(project/"private"/("water%d"%number),row["name"],decoder)
            need(proof["execution_models"]==[0,4] and proof["all_referenced_spirv_validated"],"spirv")
            print("WATER_ANDROID_VERIFIED",number,json.dumps(proof,sort_keys=True))
            verified.append(number)
        except Exception as err:
            print("WATER_ANDROID_BLOCKED",number,failure(err))
    print("WATER_SUMMARY",json.dumps(dict(compiled=verified,expected=len(TARGETS),
          production=False,device_pixels=False)))
    need(set(verified)==set(TARGETS),"incomplete_android_batch")

if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    if cmd=="stage": stage(Path(a),Path(b))
    elif cmd=="verify": verify(Path(a),Path(b))
    else: raise SystemExit(2)
