// Private read-only observation of the imported source-backed Light components.
using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UObject=UnityEngine.Object;

public static partial class GTPrivateLightImport {
    [Serializable] public class ExtendedExpected {public string run_id;public ExtendedCase[] cases;}
    [Serializable] public class ExtendedCase {public string id;public bool effective_active;}
    [Serializable] public class ExtendedField {public string name;public bool observed;public double value;}
    [Serializable] public class ExtendedObserved {
        public string id;public bool identity_exact,effective_active,cookie_null;
        public List<ExtendedField> fields=new List<ExtendedField>();
    }
    [Serializable] public class ExtendedReceipt {
        public string run_id,commitment_sha256,status="INCONCLUSIVE";
        public bool private_guard;
        public List<ExtendedObserved> cases=new List<ExtendedObserved>();
    }
    static void ExtendedGet(ExtendedObserved c,string name,Func<double> read){
        var row=new ExtendedField{name=name};c.fields.Add(row);
        try{
            double v=read();if(Double.IsNaN(v)||Double.IsInfinity(v))return;
            row.observed=true;row.value=v;
        }catch(Exception){}
    }
    static void ObserveExtendedLights(string guid,Dictionary<string,UObject> found){
        var r=new ExtendedReceipt{run_id=FreshExpected.run_id,commitment_sha256=FreshDigest,private_guard=true};
        try {
            string file=Path.Combine(FreshPrivate,"expected-extended-light.json");
            FreshNeed(FreshSha(file)==FreshExpected.extended);
            var p=JsonUtility.FromJson<ExtendedExpected>(File.ReadAllText(file));
            FreshNeed(p!=null&&p.run_id==r.run_id&&p.cases.Length==107);
            foreach(var n in p.cases){
                FreshNeed(found.TryGetValue(n.id,out UObject o)&&o is Light);
                var l=(Light)o;
                var row=new ExtendedObserved{id=n.id,identity_exact=Id(l,guid)==n.id,
                      effective_active=l.isActiveAndEnabled,cookie_null=l.cookie==null};
                r.cases.Add(row);
                ExtendedGet(row,"shadow_type",()=> (int)l.shadows);
                ExtendedGet(row,"shadow_resolution",()=> (int)l.shadowResolution);
                ExtendedGet(row,"shadow_custom_resolution",()=>l.shadowCustomResolution);
                ExtendedGet(row,"shadow_strength",()=>l.shadowStrength);
                ExtendedGet(row,"shadow_bias",()=>l.shadowBias);
                ExtendedGet(row,"shadow_normal_bias",()=>l.shadowNormalBias);
                ExtendedGet(row,"shadow_near_plane",()=>l.shadowNearPlane);
                ExtendedGet(row,"culling_mask",()=>unchecked((uint)l.cullingMask));
                ExtendedGet(row,"render_mode",()=> (int)l.renderMode);
                ExtendedGet(row,"spot_angle",()=>l.spotAngle);
                ExtendedGet(row,"bounce_intensity",()=>l.bounceIntensity);
                ExtendedGet(row,"cookie_size",()=>l.cookieSize);
                ExtendedGet(row,"inner_spot_angle",()=>l.innerSpotAngle);
                ExtendedGet(row,"color_temperature",()=>l.colorTemperature);
                ExtendedGet(row,"use_color_temperature",()=>l.useColorTemperature?1:0);
                ExtendedGet(row,"lightmap_bake_type",()=> (int)l.lightmapBakeType);
            }
            r.status="OBSERVED";
        }finally{
            File.WriteAllText(Path.Combine(FreshPrivate,"extended-light-receipt.json"),JsonUtility.ToJson(r));
        }
    }
}
