"""Private, source-only recovery of the additional single-route sky programs."""
import contextlib
import hashlib
import io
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
    return recovered


if __name__=="__main__":
    compiler.need(replay(Path(sys.argv[1])).keys()==PINS.keys(),"incomplete_sky_recovery")
