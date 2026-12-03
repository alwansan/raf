"""Authenticate only the original Depth shader owner and managed DLL; output private query."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unittest
from scripts.w1_stage_zip2_owners import ZIP2_SHA, PINS, fingerprint, safe, stage
from scripts.w1_depth_shaderlab import property_name

OWNER="Raft_Data/sharedassets0.assets"
DLL="Raft_Data/Managed/Assembly-CSharp.dll"
DLL_PIN=(3211776,"0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e")
OBJECT_SHA="cf978dad4f4c67e57fb58448cee7a8c033c30d1491ef54b0a6ad887317fba75a"
PARSED_SHA="5c38b0b937b77edbcf1ba84a808d18408fec2106bbfd41ac1120fd76dda2c697"
NAME="UltimateWater/Depth/Depth Copy"

def require(value):
    if not value:
        raise ValueError("depth_source_contract")

def identifier(value):
    require(type(value) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,255}",value) is not None)
    return value

def extract(parsed):
    require(parsed.get("m_Name")==NAME)
    subs=parsed["m_SubShaders"]
    require([len(s["m_Passes"]) for s in subs]==[6,3])
    textures,fog=[],[]
    for sub in subs:
        for p in sub["m_Passes"]:
            names={}
            for name,index in p["m_NameIndices"]:
                require(type(index) is int and index not in names)
                names[index]=name
            state=p["m_State"]
            for key in ("fogDensity","fogStart","fogEnd"):
                value=property_name(state[key])
                require(value is not None)
                fog.append(identifier(value))
            for field in ("progVertex","progFragment"):
                common=p[field].get("m_CommonParameters") or {}
                rows=common.get("m_TextureParams",[])
                require(isinstance(rows,list))
                for row in rows:
                    idx=row["m_NameIndex"]
                    require(type(idx) is int and idx in names)
                    textures.append(identifier(names[idx]))
    require(len(textures)==15 and len(fog)==27)
    return {"name":NAME,"textures":sorted(set(textures)),"fog":sorted(set(fog))}

def prepare(checkout,private):
    safe(checkout); safe(private)
    require(not private.exists())
    require(subprocess.check_output(["git","-C",str(checkout),"rev-parse","HEAD"],text=True).strip()==ZIP2_SHA)
    manifest=checkout/"RAFT_FILE_MANIFEST.tsv"
    require(subprocess.check_output(["git","-C",str(checkout),"hash-object","RAFT_FILE_MANIFEST.tsv"],text=True).strip()=="4201fda426d80caba36c275ceaddb440b05c5b4e")
    dll=checkout/"Raft"/DLL
    safe(dll)
    require(fingerprint(dll)==DLL_PIN)
    private.mkdir(mode=0o700)
    result=stage(checkout,private/"owner",{OWNER:PINS[OWNER]})
    require(result["verified_bytes"]==115978112 and not result["lfs_used"])
    import UnityPy
    owner=private/"owner"/OWNER
    env=UnityPy.load(str(owner))
    obj=env.file.objects[2407]
    require(obj.type.name=="Shader" and hashlib.sha256(obj.get_raw_data()).hexdigest()==OBJECT_SHA)
    parsed=obj.read_typetree()["m_ParsedForm"]
    require(hashlib.sha256(json.dumps(parsed,sort_keys=True,separators=(",",":")).encode()).hexdigest()==PARSED_SHA)
    query=extract(parsed)
    with (private/"query.json").open("x",encoding="utf-8") as f:
        json.dump(query,f,sort_keys=True)
    require(fingerprint(owner)==PINS[OWNER] and fingerprint(dll)==DLL_PIN)
    print("GT_DEPTH_MANAGED_SOURCE_AUTHENTICATED owner_bytes=115978112 dll_bytes=3211776 texture_occurrences=15 fog_occurrences=27")

class Controls(unittest.TestCase):
    def fixture(self):
        def p(n):
            return {"m_NameIndices":[("_T",0),("_U",1)],
                    "m_State":{k:{"name":{"name":"_F"},"val":0} for k in ("fogDensity","fogStart","fogEnd")},
                    "progVertex":{"m_CommonParameters":{"m_TextureParams":[]}},
                    "progFragment":{"m_CommonParameters":{"m_TextureParams":[{"m_NameIndex":i} for i in range(n)]}}}
        return {"m_Name":NAME,"m_SubShaders":[{"m_Passes":[p(n) for n in (1,2,2,1,2,2)]},{"m_Passes":[p(n) for n in (1,2,2)]}]}
    def test_exact(self):
        self.assertEqual(extract(self.fixture()),{"name":NAME,"textures":["_T","_U"],"fog":["_F"]})
    def test_missing_pass(self):
        x=self.fixture();x["m_SubShaders"][1]["m_Passes"].pop()
        with self.assertRaises(ValueError): extract(x)
    def test_wrong_name(self):
        x=self.fixture();x["m_Name"]="other"
        with self.assertRaises(ValueError): extract(x)
    def test_wrong_resource(self):
        x=self.fixture();x["m_SubShaders"][0]["m_Passes"][0]["progFragment"]["m_CommonParameters"]["m_TextureParams"][0]["m_NameIndex"]=2
        with self.assertRaises(ValueError): extract(x)
    def test_fog_sentinel(self):
        x=self.fixture();x["m_SubShaders"][0]["m_Passes"][0]["m_State"]["fogDensity"]["name"]="<noninit>"
        with self.assertRaises(ValueError): extract(x)
    def test_invalid_identifier(self):
        with self.assertRaises(ValueError): identifier("private\nname")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("checkout",type=Path)
    p.add_argument("private",type=Path)
    a=p.parse_args()
    try:
        prepare(a.checkout,a.private)
    except Exception:
        print("GT_DEPTH_MANAGED_SOURCE_INCONCLUSIVE")
        return 2
    return 0
if __name__=="__main__":
    raise SystemExit(main())
