"""Private recovery and opt-in same-export installation of single-route sky programs."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from tools.gt_water_single_routes import recover as compiler

PINS={
    8:"f902fb4c51a732e2f80479186f683d3f6bdb45ac9eb2be893ce44dace84f7058",
    10:"feb80780c3eb904fcf3570b3da729af4594d305f9e9af7490a0d94941c015142",
    11:"1ec4fa1961f20c384c954ab23e1a2ecf790a873af7e3da2dd233e037125ed824",
    16:"04551379402b5d5e9e746a969448c87d42589a72ed8ddfdb2b343fb4ddfb350e",
    18:"96b1dd12ec9a653bc5376d387c4625da3efbf41e061490ae83832f34d54a3650",
    19:"1756c3ced6a354c69f73e0dc0cef3c15361a7ba67de7464313571f236351bb03",
}


OUTPUTS={
    8:"88845b4cc02d7c231a6014c106a031a1f5b0f1c2eee6b2a4690d092e6707a492",
    10:"9bd1214e8940aa70042eafef477d24bf42fd9fc9ad5cce1b2a7ca110123e6604",
    11:"4ff1fd2f6c6a1e94a38e1c75ae236f06682b2b8f04ae781a42c17f0bc1ce273f",
    16:"eb941425a69e536b6f81aa0ca58a774c94834447f56f0bce90e1c7127888456d",
    18:"1cf2aa7e4a04653072b7e5313f311a19771aee23630078e286874deee4b54c63",
    19:"7b82177ab244ff3ea01c23af0e9884b7b6ad54279b165d11401b29eda82c1e7a",
}


def replay(path):
    recovered={}
    with path.open("rb") as stream:
        owner=compiler.SerializedFile(compiler.EndianBinaryReader(stream))
        for n,digest in PINS.items():
            obj=owner.objects[n]
            compiler.need(obj.type.name=="Shader" and hashlib.sha256(obj.get_raw_data()).hexdigest()==digest,"sky_pin")
            tree=obj.read_typetree()
            name=tree["m_ParsedForm"]["m_Name"]
            compiler.need(name.startswith("Azure[Sky]/"),"sky_owner")
            if n==19:
                # This single pass repeats its enclosing LOD. Emit it once
                # at SubShader scope, where ShaderLab selects the tier.
                sub,=tree["m_ParsedForm"]["m_SubShaders"]
                single,=sub["m_Passes"]
                compiler.need(single["m_State"]["m_LOD"]==sub["m_LOD"]==100,"sky_lod")
                single["m_State"]["m_LOD"]=0
            report={}
            try:
                with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()), \
                     contextlib.redirect_stderr(io.StringIO()):
                    shader,proof=compiler.recover(tree,Path(tmp),report,n)
                    if n==19:
                        compiler.need(shader.count("\nLOD 100\n")==1,"sky_lod_output")
                    compiler.need(proof["entrypoints"]==2 and shader.count("HLSLPROGRAM")==1,"sky_pass")
                    recovered[n]=(name,shader.encode())
            except Exception as error:
                print("RAFT_SKY_BLOCKED",n,report.get("phase","layout"),compiler.failure(error),flush=True)
                continue
            print("RAFT_SKY_TRANSLATED",n,hashlib.sha256(recovered[n][1]).hexdigest(),flush=True)
    compiler.need({n:hashlib.sha256(raw).hexdigest() for n,(_,raw) in recovered.items()}
                  ==OUTPUTS and recovered.keys()==PINS.keys(),"sky_translation_drift")
    return recovered


def install(root):
    from scripts import gt_install_landscape as land
    from scripts.gt_install_original_particle108 import shader_meta_index
    prior=land.prior
    root=prior.check_safe_ancestors(root)
    project=root/"project/ExportedProject"
    assets=project/"Assets"
    owner="globalgamemanagers.assets"
    trace=json.loads(prior.read_bounded(root/"private-export-lineage.json",40_000_000))
    protected=json.loads(prior.read_bounded(root/"gt-full-smoke-private-unchanged-material-meta.json",80_000_000))
    before=json.loads(prior.read_bounded(root/"gt-landscape-postrestore-safe.json",65536))
    compiler.need(prior.audit(project,rank_dummy_targets=True)==before,"sky_preflight")
    index=shader_meta_index(assets)
    writes=[]
    for n,(name,raw) in replay(root/"gt-native-remaining-original/Raft_Data"/owner).items():
        path,_=prior.traced_shader(assets,trace,(owner,n),batch_index=index)
        old=prior.read_bounded(path,prior.MAX_SHADER)
        compiler.need(b"DummyShaderTextExporter" in old and b"DummyShaderTextExporter" not in raw
                      and 0<len(raw)<=prior.MAX_SHADER and
                      prior.exported_shader_identity(old.decode("utf-8-sig"))==name==
                      prior.exported_shader_identity(raw.decode()),"sky_target")
        writes.append((path,old,raw))
    compiler.need(len({x[0] for x in writes})==len(writes)==6,"sky_alias")
    def verify():
        counts=land.verify(project,protected)["counts"]
        key="shader_files_with_dummy_exporter_marker"
        compiler.need(counts[key]==before["counts"][key]-6,"sky_delta")
    prior.commit(writes,verify)
    print("RAFT_SKY_INSTALLED traced=6 protected=true")


if __name__=="__main__":
    if sys.argv[1:2]==["--install"]:
        install(Path(sys.argv[2]))
    else:
        replay(Path(sys.argv[1]))
