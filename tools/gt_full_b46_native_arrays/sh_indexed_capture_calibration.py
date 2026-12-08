"""Authored mixed direct/indexed Unity draw calibration. No original bytes.

Generate a disposable observer and C# probe from exact proven canary inputs.
A capture window selects command kind, count and instance count, never guesses
shader identity from a matching index count. Exact capture population and
independent readback are required. No original runtime identity is admitted.
"""
import argparse
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from tools.gt_full_b46_native_arrays.sh_unity_live_graphics_canary.verify import inspect, binary

DIRECT = frozenset((1,6,8))
INDEXED = frozenset((2,3,4,5,7,9))
def need(ok, code):
    if not ok: raise ValueError(code)

def once(s,a,b):
    need(s.count(a)==1,"patch_anchor")
    return s.replace(a,b,1)

def expected(index):
    need(type(index) is int and 0<=index<=9,"case_index")
    return ("draw",3,1) if index in DIRECT else ("draw_indexed",6,1)

def patch_layer(s):
    s=once(s,'    if(count!=3||instances_count!=1)return;\n','')
    old='''    std::ifstream marker(dir+"/capture.marker");
    if(!(marker>>label)||marker>>extra||!token(label,48))return;
    if(label.size()!=6||label.substr(0,5)!="case-"||label[5]<'0'||label[5]>'9')return;'''
    new='''    std::ifstream marker(dir+"/capture.marker");
    if(!marker)return;
    std::string expected_kind;
    uint32_t expected_count=0,expected_instances=0;
    if(!(marker>>label>>expected_kind>>expected_count>>expected_instances)||marker>>extra||
        !token(label,48)||label.size()!=6||label.substr(0,5)!="case-"||label[5]<'0'||label[5]>'9'||
        (expected_kind!="draw"&&expected_kind!="draw_indexed")||
        expected_count<1||expected_count>1000000||expected_instances<1||expected_instances>64){
        const char failure='1';exclusive_write(dir+"/capture-error",&failure,1);return;
    }
    if(expected_kind!=kind||count!=expected_count||instances_count!=expected_instances)return;'''
    return once(s,old,new)

def patch_editor(s):
    s=once(s,'        var cmd=new CommandBuffer{name="GT authored explicit attachment"};',
        '''        var cmd=new CommandBuffer{name="GT authored explicit attachment"};
        bool indexed=index!=1&&index!=6&&index!=8;
        Mesh mesh=null;''')
    s=once(s,'                cmd.DrawProcedural(Matrix4x4.identity,mat,0,MeshTopology.Triangles,3,1,block);',
        '''                if(indexed){
                    mesh=new Mesh{name="GT authored indexed fullscreen"};
                    mesh.vertices=new[]{new Vector3(-1,-1,0),new Vector3(3,-1,0),new Vector3(-1,3,0)};
                    mesh.SetIndices(new[]{0,1,2,0,1,2},MeshTopology.Triangles,0,true);
                    Need(mesh.subMeshCount==1&&mesh.GetIndexCount(0)==6&&mesh.GetTopology(0)==MeshTopology.Triangles);
                    cmd.DrawMesh(mesh,Matrix4x4.identity,mat,0,0,block);
                }else cmd.DrawProcedural(Matrix4x4.identity,mat,0,MeshTopology.Triangles,3,1,block);''')
    s=once(s,'            File.WriteAllText(marker+".tmp","case-"+index+"\\n");File.Move(marker+".tmp",marker);',
        '            File.WriteAllText(marker+".tmp","case-"+index+(indexed?" draw_indexed 6 1\\n":" draw 3 1\\n"));File.Move(marker+".tmp",marker);')
    return once(s,'        }finally{if(File.Exists(marker))File.Delete(marker);if(File.Exists(marker+".tmp"))File.Delete(marker+".tmp");cmd.Release();}',
        '        }finally{if(File.Exists(marker))File.Delete(marker);if(File.Exists(marker+".tmp"))File.Delete(marker+".tmp");cmd.Release();if(mesh!=null)UnityEngine.Object.DestroyImmediate(mesh);}')

def read(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"file_extent")
    b=p.read_bytes();need(0<len(b)<=limit,"file_extent");return b

def capture(root):
    need(root.is_dir() and not root.is_symlink() and not (root/"capture-error").exists() and not (root/"capture.marker").exists(),"capture_boundary")
    metas=sorted(root.glob("*.meta"));need(len(metas)==9,"draw_count")
    rows={};serials=set();wanted=set()
    for p in metas:
        m=re.fullmatch(r"(case-([1-9]))-([0-9]{1,2})\.meta",p.name);need(m is not None,"marker")
        label,i,serial=m[1],int(m[2]),int(m[3]);need(i not in rows and serial not in serials and serial<64,"unique")
        serials.add(serial)
        a=read(p,1024).decode("ascii").split();kind,count,inst=expected(i)
        need(len(a)==6 and a[:4]==[label,kind,str(count),str(inst)],"draw_metadata")
        v=p.with_suffix(".vert.spv");f=p.with_suffix(".frag.spv")
        vb,fb=read(v,1048576),read(f,1048576)
        inspect(vb,0,a[4]);need(inspect(fb,4,a[5])==[0,1],"fragment_outputs")
        rows[i]=(hashlib.sha256(vb).digest(),hashlib.sha256(fb).digest(),a[4],a[5])
        wanted.update((p.name,v.name,f.name))
    need(set(rows)==set(range(1,10)) and {p.name for p in root.iterdir()}==wanted,"capture_population")
    d={rows[i] for i in DIRECT};x={rows[i] for i in INDEXED}
    return dict(captured_draws=9,direct_draws=len(DIRECT),indexed_draws=len(INDEXED),exact_stage_modules=18,
        fragment_two_output_rows=9,clear_case_no_matching_draw=True,all_indexed_counts_exact=True,
        distinct_direct_pairs=len(d),distinct_indexed_pairs=len(x),common_pairs=len(d&x),
        distinct_pairs=len(d|x),direct_indexed_same_module_pair=len(d)==len(x)==len(d&x)==1)

def audit(a):
    prior=json.loads(read(a.prior,65536))["observed"];pixels=json.loads(read(a.pixels,65536))
    need(prior==pixels and pixels["exact_float_lanes"]==5120,"pixel_replay")
    q=capture(a.private/"vktrace")
    q.update(scope="authored_unity_vulkan_mixed_direct_indexed_draw_capture",exact_prior_pixel_replay=True,
        original_source_acquired=False,original_binary_module_identity_verified=False,actual_runtime_descriptor_values_verified=False,
        original_output_causality_verified=False,production=False,device=False,XAPK=False)
    return q

class Controls(unittest.TestCase):
    def fixture(self,root):
        for i in range(1,10):
            k,c,n=expected(i);p=root/("case-%d-%d.meta"%(i,i))
            p.write_text("case-%d %s %d %d main main\n"%(i,k,c,n))
            p.with_suffix(".vert.spv").write_bytes(binary(0,[]))
            p.with_suffix(".frag.spv").write_bytes(binary(4,[0,1]))
    def run_capture(self,mutate=None):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);self.fixture(root)
            if mutate:mutate(root)
            return capture(root)
    def test_exact(self):
        q=self.run_capture();self.assertEqual((q["direct_draws"],q["indexed_draws"]),(3,6))
        self.assertTrue(q["direct_indexed_same_module_pair"])
    def test_wrong_kind(self):
        def m(r):p=r/"case-2-2.meta";p.write_text("case-2 draw 6 1 main main\n")
        with self.assertRaisesRegex(ValueError,"draw_metadata"):self.run_capture(m)
    def test_wrong_count(self):
        def m(r):p=r/"case-2-2.meta";p.write_text("case-2 draw_indexed 3 1 main main\n")
        with self.assertRaisesRegex(ValueError,"draw_metadata"):self.run_capture(m)
    def test_wrong_instance(self):
        def m(r):p=r/"case-2-2.meta";p.write_text("case-2 draw_indexed 6 2 main main\n")
        with self.assertRaisesRegex(ValueError,"draw_metadata"):self.run_capture(m)
    def test_wrong_entry(self):
        def m(r):p=r/"case-2-2.meta";p.write_text("case-2 draw_indexed 6 1 other main\n")
        with self.assertRaisesRegex(ValueError,"entry_model"):self.run_capture(m)
    def test_clear_draw(self):
        def m(r):(r/"case-0-0.meta").write_text("case-0 draw_indexed 6 1 main main\n")
        with self.assertRaisesRegex(ValueError,"draw_count"):self.run_capture(m)
    def test_extra_file(self):
        with self.assertRaisesRegex(ValueError,"capture_population"):self.run_capture(lambda r:(r/"extra").write_text("x"))
    def test_missing_module(self):
        with self.assertRaisesRegex(ValueError,"file_extent"):self.run_capture(lambda r:(r/"case-2-2.vert.spv").unlink())
    def test_distinct_pair_not_identity(self):
        def m(r):
            p=r/"case-2-2.vert.spv";b=bytearray(p.read_bytes());b[8:12]=(1).to_bytes(4,"little");p.write_bytes(b)
        q=self.run_capture(m);self.assertFalse(q["direct_indexed_same_module_pair"]);self.assertEqual(q["distinct_indexed_pairs"],2)
    def test_patch_anchor(self):
        with self.assertRaisesRegex(ValueError,"patch_anchor"):patch_layer("missing")
    def test_case_partition(self):self.assertEqual(DIRECT|INDEXED,set(range(1,10)));self.assertFalse(DIRECT&INDEXED)
    def test_private_error(self):
        with self.assertRaisesRegex(ValueError,"capture_boundary"):self.run_capture(lambda r:(r/"capture-error").write_text("1"))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("selftest","patch","audit"))
    for k in ("layer","editor","out-layer","out-editor","private","pixels","prior","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_SH_INDEXED_CAPTURE_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="patch":
            for src,dst,fn in ((a.layer,a.out_layer,patch_layer),(a.editor,a.out_editor,patch_editor)):
                result=fn(read(src,1048576).decode("utf8"))
                with dst.open("x") as f:f.write(result)
            print("GT_SH_INDEXED_CAPTURE_PATCH_PASS")
        else:
            q=audit(a)
            with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
            print("GT_SH_INDEXED_CAPTURE_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        reason=str(e);print("GT_SH_INDEXED_CAPTURE_INCONCLUSIVE="+(reason if re.fullmatch(r"[a-z0-9_]{1,80}",reason) else "other"));raise SystemExit(2) from None

if __name__=="__main__":main()
