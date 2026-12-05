"""Stage a separate authored player for one-channel interventions.

No original assets are acquired by this module. The player uses a single
native texture object across the three native arms, uploads exact alternate
raw bytes in place, and restores its baseline before original ETC rollback.
Actual integration and admission remain separate from source staging.
"""
import argparse
from pathlib import Path
import unittest

SOURCE=Path("tools/white_mesh_batch/Wm01NormalSceneContrast.cs")
ARMS=("ETC","NATIVE_BASE","CHANNEL_INVERTED","NATIVE_ROLLBACK")

def need(ok):
    if not ok:raise ValueError("normal_channel_player_stage_contract")

def once(s,a,b):
    need(s.count(a)==1)
    return s.replace(a,b,1)

def player(s):
    # Only accept known authored source anchors. Preserve all previous scene,
    # material, sampler, geometry, light, camera and four-input gates.
    s=once(s,"public bool normal_contrast;public string normal_slot,normal_packed_sha,normal_unpacked_sha;",
        "public bool normal_contrast,channel_intervention;public string normal_slot,normal_base_sha,normal_variant_sha,channel;")
    s=once(s,"public bool normal_packed_exact,normal_unpacked_exact,normal_rollback_exact,only_normal_binding_changed;",
        "public bool normal_base_exact,normal_variant_exact,normal_rollback_exact,only_normal_binding_changed,channel_payload_isolated,native_object_reused,native_rollback_exact;\n   public string channel;\n   public int channel_changed_texels;")
    s=once(s,"public string name;public bool bundle_sha_exact,scene_path_exact,scene_loaded,geometry_counts_exact",
        "public string name;public bool channel_payload_exact,bundle_sha_exact,scene_path_exact,scene_loaded,geometry_counts_exact")
    s=once(s," IEnumerator Start(){",''' static void LoadExact(Texture2D t,byte[] raw,string expected,Sampler sampler,Tex spec){
   Need(t!=null&&raw.Length==5592404&&Hash(raw)==expected);
   t.LoadRawTextureData(raw);t.Apply(false,false);
   Need(t.width==spec.width&&t.height==spec.height&&t.mipmapCount==spec.mips&&t.format==TextureFormat.RGBA32&&!GraphicsFormatUtility.IsSRGBFormat(t.graphicsFormat)&&Match(t,sampler)&&Hash(t.GetRawTextureData<byte>().ToArray())==expected);
 }
 static int Isolated(byte[] a,byte[] b,int channel){
   Need(a!=null&&b!=null&&a.Length==5592404&&b.Length==a.Length&&channel>=0&&channel<4);
   int changed=0;
   for(int i=0;i<a.Length;i++){
     if(i%4==channel){Need(b[i]==255-a[i]);changed++;}
     else Need(a[i]==b[i]);
   }
   Need(changed==1398101);return changed;
 }
 IEnumerator Start(){''')
    s=once(s,"q.normal_contrast&&q.arms.Length==1","q.normal_contrast&&q.channel_intervention&&q.channel!=null&&q.channel.Length==1&&\"RGBA\".Contains(q.channel)&&q.normal_base_sha!=q.normal_variant_sha&&q.arms.Length==1")
    s=once(s,"Texture2D packed=null,unpacked=null;Material m=null;",
        "Texture2D native=null;byte[] baseline=null,variant=null;Material m=null;")
    s=once(s,'''r.phase="native_packed";packed=Native(root,"integrated-bundle",q.normal_packed_sha,spec,sampler,q.normal_bytes);r.normal_packed_exact=true;
         r.phase="native_unpacked";unpacked=Native(root,"mesh-bundle",q.normal_unpacked_sha,spec,sampler,q.normal_bytes);r.normal_unpacked_exact=true;''',
        '''r.phase="native_base";native=Native(root,"integrated-bundle",q.normal_base_sha,spec,sampler,q.normal_bytes);r.normal_base_exact=true;
         r.phase="channel_payload";baseline=File.ReadAllBytes(Path.Combine(root,"integrated-bundle"));variant=File.ReadAllBytes(Path.Combine(root,"mesh-bundle"));
         Need(Hash(baseline)==q.normal_base_sha&&Hash(variant)==q.normal_variant_sha);
         r.channel=q.channel;r.channel_changed_texels=Isolated(baseline,variant,"RGBA".IndexOf(q.channel,StringComparison.Ordinal));r.channel_payload_isolated=true;''')
    s=once(s,'''var names=new[]{"ETC","PACKED","UNPACKED","ETC_rollback"};var texs=new Texture[]{old,packed,unpacked,old};''',
        '''var names=new[]{"ETC","NATIVE_BASE","CHANNEL_INVERTED","NATIVE_ROLLBACK"};var texs=new Texture[]{old,native,native,native};''')
    s=once(s,"m.SetTexture(q.normal_slot,texs[i]);spec.format=(i==1||i==2)?4:originalFormat;",
        '''if(i>0){
               byte[] raw=i==2?variant:baseline;string digest=i==2?q.normal_variant_sha:q.normal_base_sha;
               LoadExact(native,raw,digest,q.normal_sampler,spec);
               arm.channel_payload_exact=true;if(i==2)r.normal_variant_exact=true;if(i==3)r.native_rollback_exact=true;
             }
             m.SetTexture(q.normal_slot,texs[i]);spec.format=i>0?4:originalFormat;''')
    s=once(s,"Observe(scene,q,input,arm,stream);",
        '''Observe(scene,q,input,arm,stream);
             if(i>0){
               string digest=i==2?q.normal_variant_sha:q.normal_base_sha;
               Need(m.GetTexture(q.normal_slot)==native&&Hash(native.GetRawTextureData<byte>().ToArray())==digest&&Match(native,q.normal_sampler));
             }''')
    s=once(s,'''r.phase="rollback";m.SetTexture(q.normal_slot,old);''',
        '''r.phase="rollback";r.native_object_reused=texs[1]==native&&texs[2]==native&&texs[3]==native;
           m.SetTexture(q.normal_slot,old);''')
    s=once(s,"Need(r.normal_rollback_exact);ok=r.failure_category==null;",
        "Need(r.normal_rollback_exact&&r.native_object_reused&&r.native_rollback_exact&&r.normal_base_exact&&r.normal_variant_exact&&r.channel_payload_isolated);ok=r.failure_category==null;")
    s=once(s,"if(packed!=null)Destroy(packed);if(unpacked!=null)Destroy(unpacked);","if(native!=null)Destroy(native);")
    # These names cannot be inherited as misleading claims about encoding.
    need(all(x not in s for x in ("normal_packed_sha","normal_unpacked_sha","normal_packed_exact","normal_unpacked_exact",'"PACKED"','"UNPACKED"','"ETC_rollback"')))
    return s

def stage(out):
    need(not out.exists())
    out.write_text(player(SOURCE.read_text()))
    print("WM01_NORMAL_CHANNEL_PLAYER_STAGE=PASS source_free=true")

class Controls(unittest.TestCase):
    def test_stage_exact(self):
        s=SOURCE.read_text();t=player(s)
        self.assertIn('var texs=new Texture[]{old,native,native,native}',t)
        self.assertIn("Need(b[i]==255-a[i])",t)
        self.assertIn("r.channel_changed_texels=Isolated",t)
        self.assertIn("if(i==3)r.native_rollback_exact=true",t)
        self.assertIn('sun.transform.rotation=Quaternion.Euler(40,25,0)',t)
        self.assertIn("stream.Length==64L*Size*Size*4",t)
        self.assertIn("m.SetTexture(q.normal_slot,old)",t)
    def test_changed_anchor_rejected(self):
        s=SOURCE.read_text()
        with self.assertRaises(ValueError):player(s.replace("spec.format=(i==1||i==2)?4:originalFormat;","spec.format=4;"))
        with self.assertRaises(ValueError):player(s+"\n IEnumerator Start(){")
    def test_already_staged_rejected(self):
        with self.assertRaises(ValueError):player(player(SOURCE.read_text()))

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);stage(p.parse_args().out)

if __name__=="__main__":raise SystemExit(main())
