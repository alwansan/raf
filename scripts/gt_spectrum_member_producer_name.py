"""Join the observed 40-byte/two-lane member to the exact original registry, private only."""
import argparse,os,re
from pathlib import Path
from scripts.b09_stage_original_spectrum import _selected_original
from scripts.b09_spectrum_topology_contract import OWNER,PASSES
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.verify_targeted_lfs_compute_sources import EXPECTED,verify_sources
def need(ok,why):
    if not ok:raise ValueError(why)
def member(p):
    names=original_name_registry(p["m_NameIndices"])
    c=p["progFragment"]["m_CommonParameters"]
    bindings={b["m_NameIndex"] for b in c["m_ConstantBufferBindings"]}
    banks=[b for b in c["m_ConstantBuffers"] if b["m_NameIndex"] in bindings and b["m_Size"]==112]
    need(len(banks)==1,"unique_bound_bank")
    bank=banks[0]
    rows=[m for m in bank["m_VectorParams"] if m["m_Type"]==0 and m["m_ArraySize"]==0 and m["m_Index"]==40 and m["m_Dim"]==2]
    need(len(rows)==1 and rows[0]["m_NameIndex"] in names,"unique_member_geometry")
    name=names[rows[0]["m_NameIndex"]]
    need(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,255}",name) is not None,"member_identifier")
    return name
def select(parsed):
    passes=parsed["m_SubShaders"][0]["m_Passes"]
    need(len(passes)==7,"pass_count")
    a,b=(member(passes[i]) for i in (2,5))
    need(a==b,"shared_member_identity")
    return a
def selftest():
    def fixture(name="_AuthoredProbe",off=40,dim=2):
        return {"m_NameIndices":[["authored_bank",1],[name,2]],"progFragment":{"m_CommonParameters":{
            "m_ConstantBufferBindings":[{"m_NameIndex":1,"m_Index":0}],
            "m_ConstantBuffers":[{"m_NameIndex":1,"m_Size":112,"m_VectorParams":[
                {"m_NameIndex":2,"m_Type":0,"m_ArraySize":0,"m_Index":off,"m_Dim":dim}]}]}}}
    need(member(fixture())=="_AuthoredProbe","positive")
    for bad in (fixture(off=44),fixture(dim=4),fixture(name="invalid name")):
        try:member(bad)
        except ValueError:pass
        else:raise ValueError("negative")
    p=[fixture() for _ in range(7)]
    need(select({"m_SubShaders":[{"m_Passes":p}]})=="_AuthoredProbe","join")
    p[5]=fixture(name="_Other")
    try:select({"m_SubShaders":[{"m_Passes":p}]})
    except ValueError:pass
    else:raise ValueError("different_name")
    print("GT_MEMBER_SOURCE_GEOMETRY_6_CONTROLS_PASS")
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--selftest",action="store_true");a.add_argument("--source",type=Path);a.add_argument("--private-out",type=Path)
    x=a.parse_args()
    try:
        if x.selftest:selftest();return 0
        source,out=x.source.absolute(),x.private_out.absolute()
        need(source.is_dir() and not source.is_symlink() and out.parent.is_dir() and not out.parent.is_symlink() and not out.exists() and not out.is_symlink() and not out.is_relative_to(source),"private_path")
        verify_sources(source,expected={OWNER:EXPECTED[OWNER]})
        pathid,_,tree,auth=_selected_original(source)
        need(pathid==2432 and auth.get("authenticated_original_passes")==PASSES and auth.get("authenticated_variant_stage_programs")==28,"source_attestation")
        name=select(tree["m_ParsedForm"])
        fd=os.open(str(out),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:f.write(name)
        print("GT_MEMBER_SOURCE_GEOMETRY_SAFE passes=2 byte_offset=40 lanes=2 shared_identity=true private_only=true")
        return 0
    except Exception as e:
        print("GT_MEMBER_SOURCE_GEOMETRY_BLOCKED error_type="+type(e).__name__)
        return 2
if __name__=="__main__":raise SystemExit(main())
