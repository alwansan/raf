"""Private exact-source overlap gate for previously recovered Shader48 packets.

The source and candidate identities MUST be independently rederived by the
caller from authenticated original objects, not accepted from packet JSON.
The packet from gt_original_921_all_variants.stage_private is checked against
the fresh source ParsedForm and every exact source stage occurrence and DXBC
byte sequence. This is source packet equivalence, not ShaderLab, Unity bundle,
parameter ABI, renderer or runtime admission. Only aggregate counts returned.
"""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

MAX_ROWS=16384
MAX_CODE=16*1024*1024
MAX_TOTAL=256*1024*1024
STAGES=(("progVertex",1),("progFragment",0),("progGeometry",2),("progHull",3),("progDomain",4))

def need(ok,code):
    if not ok:raise ValueError(code)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf8")

def identity(value):
    need(type(value) is tuple and len(value)==3,"source_identity_shape")
    owner,path_id,digest=value
    need(type(owner) is str and re.fullmatch(r"[A-Za-z0-9_.-]+",owner) is not None and owner not in (".",".."),"source_owner")
    need(type(path_id) is int and path_id!=0 and -(1<<63)<=path_id<(1<<63),"source_path_id")
    need(type(digest) is str and re.fullmatch(r"[0-9a-f]{64}",digest) is not None,"source_raw_digest")
    return value

def location(si,pi,stage,bucket,ordinal):
    need(all(type(x) is int and 0<=x<MAX_ROWS for x in (si,pi,ordinal)),"source_occurrence")
    need(type(stage) is int and stage in (0,1,2,3,4),"source_stage")
    need(bucket is None or type(bucket) is int and 0<=bucket<128,"source_bucket")
    return si,pi,stage,bucket,ordinal

def source_inventory(parsed,table,*,variants,linker):
    need(type(parsed) is dict and type(parsed.get("m_SubShaders")) is list and 0<len(parsed["m_SubShaders"])<=128,"source_subshaders")
    need(type(table) is list and 0<len(table)<=100000,"source_table")
    rows={};unique={};total=0
    for si,sub in enumerate(parsed["m_SubShaders"]):
        need(type(sub) is dict and type(sub.get("m_Passes")) is list and len(sub["m_Passes"])<=1024,"source_passes")
        for pi,p in enumerate(sub["m_Passes"]):
            need(type(p) is dict,"source_pass")
            for field,stage in STAGES:
                program=p.get(field)
                if program is None:continue
                need(type(program) is dict,"source_program")
                legacy=program.get("m_SubPrograms",[]);player=program.get("m_PlayerSubPrograms",[])
                need(type(legacy) is list and type(player) is list and len(player)<=128 and all(type(x) is list for x in player),"source_variants")
                need(len(rows)+len(legacy)+sum(len(x) for x in player)<=MAX_ROWS,"source_row_budget")
                for bucket,ordinal,meta in variants(program):
                    key=location(si,pi,stage,bucket,ordinal)
                    need(key not in rows and type(meta) is dict,"source_duplicate_occurrence")
                    code,origin=linker(meta,table,stage)
                    need(type(code) is bytes and 0<len(code)<=MAX_CODE and type(origin) is dict,"source_stage_link")
                    digest=hashlib.sha256(code).hexdigest()
                    ident=(stage,digest)
                    if ident not in unique:
                        total+=len(code);need(total<=MAX_TOTAL,"source_code_budget")
                        unique[ident]=code
                    else:need(unique[ident]==code,"source_digest_collision")
                    rows[key]=(canonical(meta),canonical(origin),ident)
    need(0<len(rows)<=MAX_ROWS,"source_stage_population")
    return rows,unique

def permutation(meta):
    return tuple(canonical(meta.get(k)) for k in ("m_ShaderHardwareTier","m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices"))

def source_pairs(source):
    groups={}
    for key,(meta,_,_) in source.items():
        si,pi,stage,bucket,_=key
        if stage not in (0,1):continue
        g=(si,pi,bucket,permutation(json.loads(meta)))
        groups.setdefault(g,{0:[],1:[]})[stage].append(key)
    pairs=set()
    for group in groups.values():
        need(len(group[0])<=1 and len(group[1])<=1,"source_ambiguous_permutation")
        if group[0] and group[1]:pairs.add((group[1][0],group[0][0]))
    return pairs

def packet_rows(packet):
    need(type(packet) is dict and type(packet.get("schema")) is int and packet["schema"]==1,"candidate_schema")
    pairs=packet.get("paired");orphans=packet.get("unpaired")
    need(type(pairs) is list and type(orphans) is list and 0<2*len(pairs)+len(orphans)<=MAX_ROWS,"candidate_row_budget")
    out={};pair_locations=set()
    def add(parent,stage,row):
        need(type(parent) is dict and type(row) is dict,"candidate_row")
        key=location(parent.get("subshader"),parent.get("pass"),stage,row.get("player_bucket"),row.get("bucket_ordinal"))
        need(key not in out,"candidate_duplicate_occurrence")
        need("player_bucket" in row and type(row.get("original_variant_metadata")) is dict and type(row.get("original_D3D11_link")) is dict,"candidate_stage_metadata")
        ref=row.get("program_ref")
        need(type(ref) is str and re.fullmatch(r"program-[0-9]{3,5}",ref) is not None,"candidate_program_path")
        out[key]=(canonical(row["original_variant_metadata"]),canonical(row["original_D3D11_link"]),ref)
        return key
    for p in pairs:
        need(type(p) is dict,"candidate_pair")
        pair_locations.add((add(p,1,p.get("vs")),add(p,0,p.get("fs"))))
    for p in orphans:
        need(type(p) is dict,"candidate_orphan")
        add(p,p.get("stage"),p.get("variant"))
    return out,pair_locations

def read_code(root,ref):
    root=Path(root);folder=root/ref;path=folder/"source.dxbc"
    need(root.is_dir() and not root.is_symlink() and folder.is_dir() and not folder.is_symlink()
         and path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),"candidate_program_file")
    need(0<path.stat().st_size<=MAX_CODE,"candidate_code_budget")
    data=path.read_bytes()
    need(0<len(data)<=MAX_CODE,"candidate_code_budget")
    return data

def verify_packet(source_identity,candidate_identity,parsed,table,packet,root,*,variants,linker):
    need(identity(source_identity)==identity(candidate_identity),"different_original_shader_identity")
    need(type(packet) is dict and type(packet.get("original_shader_ParsedForm_full_private")) is dict
         and canonical(packet["original_shader_ParsedForm_full_private"])==canonical(parsed),"candidate_parsed_form_drift")
    source,codes=source_inventory(parsed,table,variants=variants,linker=linker)
    candidate,pairs=packet_rows(packet)
    need(set(source)==set(candidate),"candidate_occurrence_population")
    need(source_pairs(source)==pairs,"candidate_variant_pairing_drift")
    checked={};ref_identity={};total=0
    for key,(metadata,origin,ident) in source.items():
        cm,co,ref=candidate[key]
        need((metadata,origin)==(cm,co),"candidate_source_link_metadata_drift")
        if ref in ref_identity:need(ref_identity[ref]==ident,"candidate_cross_stage_or_program_alias")
        else:ref_identity[ref]=ident
        if ref not in checked:
            data=read_code(root,ref)
            total+=len(data);need(total<=MAX_TOTAL,"candidate_total_code_budget")
            need(data==codes[ident],"candidate_original_dxbc_drift")
            checked[ref]=ident
        else:need(checked[ref]==ident,"candidate_cross_stage_or_program_alias")
    need(set(checked.values())==set(codes),"candidate_distinct_program_population")
    return dict(source_identity_exact=True,parsed_form_exact=True,source_stage_occurrences=len(source),
        exact_candidate_occurrences=len(candidate),distinct_original_stage_programs=len(codes),
        candidate_program_directories=len(checked),source_packet_equivalence_verified=True,
        shaderlab_candidate_verified=False,parameter_abi_verified=False,unity_bundle_verified=False,
        production_install_allowed=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.ident=("authored.assets",1,"a"*64)
        self.meta={"m_BlobIndex":0,"m_KeywordIndices":[1]}
        self.parsed={"m_SubShaders":[{"m_Passes":[{"progVertex":{"m_SubPrograms":[dict(self.meta)]},"progFragment":{"m_SubPrograms":[dict(self.meta)]}}]}]}
        self.table=[(0,b"authored")]
        self.packet={"schema":1,"original_shader_ParsedForm_full_private":json.loads(json.dumps(self.parsed)),"paired":[{"subshader":0,"pass":0,
            "vs":self.row(1),"fs":self.row(0)}],"unpaired":[]}
        for stage in (0,1):
            p=self.root/("program-%03d"%stage);p.mkdir();(p/"source.dxbc").write_bytes(bytes([stage])+b"authored")
    def row(self,stage):
        return {"program_ref":"program-%03d"%stage,"player_bucket":None,"bucket_ordinal":0,
                "original_variant_metadata":dict(self.meta),"original_D3D11_link":{"blob_index":0}}
    def variants(self,p):return [(None,i,m) for i,m in enumerate(p.get("m_SubPrograms",[]))]
    def linker(self,m,t,s):return bytes([s])+t[m["m_BlobIndex"]][1],{"blob_index":m["m_BlobIndex"]}
    def check(self,identity=None):
        return verify_packet(self.ident,identity or self.ident,self.parsed,self.table,self.packet,self.root,variants=self.variants,linker=self.linker)
    def test_exact(self):
        q=self.check();self.assertEqual(q["exact_candidate_occurrences"],2);self.assertTrue(q["source_packet_equivalence_verified"]);self.assertFalse(q["production_install_allowed"])
    def test_same_name_different_source(self):
        with self.assertRaisesRegex(ValueError,"different_original_shader_identity"):self.check(("authored.assets",2,"a"*64))
    def test_raw_digest_drift(self):
        with self.assertRaisesRegex(ValueError,"different_original_shader_identity"):self.check(("authored.assets",1,"b"*64))
    def test_property_drift(self):
        self.packet["original_shader_ParsedForm_full_private"]["m_PropInfo"]={"m_Props":[]}
        with self.assertRaisesRegex(ValueError,"candidate_parsed_form_drift"):self.check()
    def test_ordinal_drift(self):
        self.packet["paired"][0]["fs"]["bucket_ordinal"]=1
        with self.assertRaisesRegex(ValueError,"candidate_occurrence_population"):self.check()
    def test_metadata_drift(self):
        self.packet["paired"][0]["fs"]["original_variant_metadata"]={"m_BlobIndex":0,"m_KeywordIndices":[2]}
        with self.assertRaisesRegex(ValueError,"candidate_source_link_metadata_drift"):self.check()
    def test_link_drift(self):
        self.packet["paired"][0]["fs"]["original_D3D11_link"]={"blob_index":1}
        with self.assertRaisesRegex(ValueError,"candidate_source_link_metadata_drift"):self.check()
    def test_code_drift(self):
        (self.root/"program-000/source.dxbc").write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError,"candidate_original_dxbc_drift"):self.check()
    def test_cross_stage_alias(self):
        self.packet["paired"][0]["fs"]["program_ref"]="program-001"
        with self.assertRaisesRegex(ValueError,"candidate_cross_stage_or_program_alias"):self.check()
    def test_duplicate_occurrence(self):
        self.packet["paired"].append(self.packet["paired"][0])
        with self.assertRaisesRegex(ValueError,"candidate_duplicate_occurrence"):self.check()
    def test_pair_split(self):
        p=self.packet["paired"].pop()
        self.packet["unpaired"]=[{"subshader":0,"pass":0,"stage":s,"variant":p[f]} for s,f in ((1,"vs"),(0,"fs"))]
        with self.assertRaisesRegex(ValueError,"candidate_variant_pairing_drift"):self.check()
    def test_ambiguous_source_permutation(self):
        self.parsed["m_SubShaders"][0]["m_Passes"][0]["progVertex"]["m_SubPrograms"].append(dict(self.meta))
        self.packet["original_shader_ParsedForm_full_private"]=json.loads(json.dumps(self.parsed))
        row=self.row(1);row["bucket_ordinal"]=1
        self.packet["unpaired"]=[{"subshader":0,"pass":0,"stage":1,"variant":row}]
        with self.assertRaisesRegex(ValueError,"source_ambiguous_permutation"):self.check()
    def test_path_escape(self):
        self.packet["paired"][0]["fs"]["program_ref"]="../program-000"
        with self.assertRaisesRegex(ValueError,"candidate_program_path"):self.check()
    def test_symlink(self):
        p=self.root/"program-000/source.dxbc";p.unlink();p.symlink_to(self.root/"program-001/source.dxbc")
        with self.assertRaisesRegex(ValueError,"candidate_program_file"):self.check()

if __name__=="__main__":unittest.main()
