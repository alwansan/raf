"""Fail-closed, source-free calibrated instrumentation of a translated HLSL pair.

Only diagnostic copies are transformed. Original entrypoint bodies are retained,
with a private name; wrapper entrypoints transport an independently authored
vertex route constant and fragment route constant. The original fragment result
remains live in blue, not in either route channel. Real source compilation,
camera readback and production admission are separate, unimplemented gates.
"""
import argparse
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

MASKS = frozenset(range(1, 32, 2))
PAIRED = frozenset((1, 3, 5, 7, 17, 19, 21, 23))
PROJECTED = MASKS - PAIRED
PREFIX = "gt_route_diag_"
TYPE = r"[A-Za-z_]\w*"
FIELD = re.compile(r"(?m)^\s*(?:\[\[vk::location\((\d+)\)\]\]\s*)?(?:nointerpolation\s+)?("+TYPE+r")\s+("+TYPE+r")\s*:\s*("+TYPE+r")\s*;\s*$")
ARG = re.compile(r"("+TYPE+r")\s+("+TYPE+r")(?:\s*:\s*("+TYPE+r"))?")

def need(ok, code):
    if not ok:
        raise ValueError(code)

def one(pattern, source, code):
    matches = list(re.finditer(pattern, source, re.M))
    need(len(matches) == 1, code)
    return matches[0]

def fields(source, name):
    m = one(r"\bstruct\s+" + re.escape(name) + r"\s*\{([^{}]*)\}\s*;", source, "marker_struct")
    body = m[1]
    rows = list(FIELD.finditer(body))
    need(rows and not FIELD.sub("", body).strip(), "marker_field_shape")
    names = [r[3] for r in rows]
    locs = {}
    for r in rows:
        if r[1] is not None:
            loc = int(r[1])
            need(loc not in locs and r[4] == "TEXCOORD"+str(loc), "marker_field_location")
            locs[loc] = r[2]
        else:
            need(not r[4].upper().startswith("TEXCOORD"), "marker_unpinned_varying")
    need(len(names) == len(set(names)), "marker_duplicate_field")
    return body, rows, locs

def entry(source, stage):
    name = "gt_"+stage+"_main"
    m = one(r"\b("+TYPE+r")\s+"+name+r"\s*\(([^()]*)\)\s*(?::\s*("+TYPE+r"))?\s*\{", source, "marker_entrypoint")
    args = [ARG.fullmatch(x.strip()) for x in m[2].split(",")] if m[2].strip() else []
    need(args and all(args), "marker_argument_shape")
    need(len({a[2] for a in args}) == len(args), "marker_duplicate_argument")
    need(len(re.findall(r"\b"+name+r"\s*\(",source)) == 1, "marker_entrypoint_reference")
    return m, args

def literal(mask):
    need(type(mask) is int and mask in MASKS, "marker_mask")
    return "("+str(8*mask+4)+".0 / 255.0)"

def instrument(source, mask, *, max_location=15):
    """Return an instrumented copy and its intended interface extension.

    The input must be a combined, pinned, translated pair. Unsupported entry or
    output shapes fail closed. Nothing writes the original shader or metadata.
    """
    value = literal(mask)
    need(PREFIX not in source, "marker_collision")
    need(type(max_location) is int and 0 <= max_location <= 31, "marker_location_budget")
    v, va = entry(source,"vs")
    f, fa = entry(source,"fs")
    need(v[1] == "gt_vs_SPIRV_Cross_Output" and v[3] is None, "marker_vertex_result")
    need(fa[0][1] == "gt_fs_SPIRV_Cross_Input" and fa[0][3] is None, "marker_fragment_input")
    need(all(a[3] is not None for a in fa[1:]), "marker_fragment_argument")
    vb, vf, vl = fields(source, v[1])
    fb, ff, fl = fields(source, fa[0][1])
    need(sum(r[4].upper()=="SV_POSITION" for r in vf)==1, "marker_position")
    need(all(vl.get(k)==typ for k,typ in fl.items()), "marker_original_interface")
    locations = [k for k in range(max_location+1) if k not in vl and k not in fl]
    need(locations, "marker_no_free_location")
    loc = locations[0]
    field = "[[vk::location(%d)]] nointerpolation float %svalue : TEXCOORD%d;" % (loc,PREFIX,loc)
    # Restrict the fragment output to a single float4 target 0. Other MRT,
    # depth or non-float4 cases must get an independently reviewed adapter.
    target = None
    if f[1] == "float4":
        need((f[3] or "").upper() in ("SV_TARGET","SV_TARGET0"),"marker_fragment_result")
    else:
        need(f[1]=="gt_fs_SPIRV_Cross_Output" and f[3] is None,"marker_fragment_result")
        _, fsrows, _ = fields(source,f[1])
        need(len(fsrows)==1 and fsrows[0][2]=="float4" and fsrows[0][4].upper() in ("SV_TARGET","SV_TARGET0"),"marker_fragment_target")
        target=fsrows[0][3]
    out = re.sub(r"\bgt_vs_main\b",PREFIX+"vs_original",source)
    out = re.sub(r"\bgt_fs_main\b",PREFIX+"fs_original",out)
    vcall=", ".join(a[2] for a in va)
    farg=fa[0][2]
    fcall=", ".join([PREFIX+"input",*(a[2] for a in fa[1:])])
    fsignature=re.sub(r"\bgt_fs_SPIRV_Cross_Input\b",PREFIX+"fs_input",f[2],count=1)
    copies=lambda rows,dst,src:"\n".join("    "+dst+"."+r[3]+" = "+src+"."+r[3]+";" for r in rows)
    original=PREFIX+"color"
    if target:
        original=PREFIX+"result."+target
    assign="float4("+farg+"."+PREFIX+"value, "+value+", dot("+original+", float4(0.125, 0.25, 0.5, 1.0)), 1.0)"
    fragments=[
        "\nstruct "+PREFIX+"vs_output {"+vb+"\n    "+field+"\n};",
        "struct "+PREFIX+"fs_input {"+fb+"\n    "+field+"\n};",
        PREFIX+"vs_output gt_vs_main("+v[2]+") {",
        "    "+v[1]+" "+PREFIX+"original = "+PREFIX+"vs_original("+vcall+");",
        "    "+PREFIX+"vs_output "+PREFIX+"output;",
        copies(vf,PREFIX+"output",PREFIX+"original"),
        "    "+PREFIX+"output."+PREFIX+"value = "+value+";",
        "    return "+PREFIX+"output;", "}",
        f[1]+" gt_fs_main("+fsignature+")"+(" : "+f[3] if f[3] else "")+" {",
        "    "+fa[0][1]+" "+PREFIX+"input;",
        copies(ff,PREFIX+"input",farg)]
    if target:
        fragments.extend(["    "+f[1]+" "+PREFIX+"result = "+PREFIX+"fs_original("+fcall+");",
                          "    "+original+" = "+assign+";", "    return "+PREFIX+"result;"])
    else:
        fragments.extend(["    float4 "+original+" = "+PREFIX+"fs_original("+fcall+");",
                          "    return "+assign+";"])
    fragments.append("}")
    return out+"\n".join(fragments)+"\n",loc

def check_interfaces(before, after, loc):
    need(len(before)==len(after)==2,"marker_interface_stages")
    for old,new in zip(before,after):
        need(loc not in old and new == {**old,loc:"float"},"marker_compiled_interface_drift")
    return True

def decode(value):
    if not isinstance(value,(float,int)):
        return None
    return next((m for m in MASKS if abs(value-(8*m+4)/255)<0.0002),None)

def classify(v,f):
    a,b=decode(v),decode(f)
    need(a is not None and a==b,"marker_stage_mismatch")
    return a,"paired" if a in PAIRED else "projected_candidate"

FIXTURE = """struct gt_vs_SPIRV_Cross_Input {
    float4 pos : POSITION;
    float4 data : TEXCOORD0;
};
struct gt_vs_SPIRV_Cross_Output {
    float4 pos : SV_POSITION;
    [[vk::location(0)]] float4 o0 : TEXCOORD0;
    [[vk::location(3)]] float4 o3 : TEXCOORD3;
};
gt_vs_SPIRV_Cross_Output gt_vs_main(gt_vs_SPIRV_Cross_Input stage_input) {
    gt_vs_SPIRV_Cross_Output o;
    o.pos = stage_input.pos;
    o.o0 = stage_input.data;
    o.o3 = stage_input.pos + stage_input.data;
    return o;
}
struct gt_fs_SPIRV_Cross_Input {
    [[vk::location(3)]] float4 v3 : TEXCOORD3;
};
struct gt_fs_SPIRV_Cross_Output {
    float4 color : SV_Target0;
};
gt_fs_SPIRV_Cross_Output gt_fs_main(gt_fs_SPIRV_Cross_Input stage_input) {
    gt_fs_SPIRV_Cross_Output o;
    o.color = stage_input.v3;
    return o;
}
"""

class Controls(unittest.TestCase):
    def test_population(self):
        self.assertEqual(len(PAIRED),8); self.assertEqual(len(PROJECTED),8)
        for m in MASKS:
            self.assertEqual(classify((8*m+4)/255,(8*m+4)/255)[0],m)
            text,loc=instrument(FIXTURE,m)
            self.assertEqual(loc,1)
            self.assertIn(PREFIX+"output."+PREFIX+"value = "+literal(m),text)
            self.assertIn("dot("+PREFIX+"result.color",text)
    def test_original_body(self):
        s,_=instrument(FIXTURE,3)
        self.assertTrue(s.startswith(FIXTURE.replace("gt_vs_main",PREFIX+"vs_original").replace("gt_fs_main",PREFIX+"fs_original")))
    def test_mismatch(self):
        with self.assertRaisesRegex(ValueError,"stage_mismatch"): classify(12/255,28/255)
    def test_collision(self):
        with self.assertRaisesRegex(ValueError,"collision"): instrument(FIXTURE+PREFIX,3)
    def test_location_budget(self):
        with self.assertRaisesRegex(ValueError,"no_free_location"): instrument(FIXTURE,3,max_location=0)
    def test_unpinned(self):
        with self.assertRaisesRegex(ValueError,"unpinned"): instrument(FIXTURE.replace("[[vk::location(3)]] ",""),3)
    def test_mrt(self):
        with self.assertRaisesRegex(ValueError,"fragment_target"): instrument(FIXTURE.replace("float4 color : SV_Target0;","float4 color : SV_Target0;\n    float4 other : SV_Target1;"),3)
    def test_interface(self):
        before=[{0:"vec4",3:"vec4"},{3:"vec4"}]
        after=[{0:"vec4",3:"vec4",1:"float"},{3:"vec4",1:"float"}]
        self.assertTrue(check_interfaces(before,after,1))
        with self.assertRaisesRegex(ValueError,"interface_drift"): check_interfaces(before,[{3:"vec4",1:"float"},after[1]],1)
    def test_bad_mask(self):
        for m in (0,2,32,True):
            with self.assertRaisesRegex(ValueError,"marker_mask"): instrument(FIXTURE,m)

def compile_pair(source,root,tag):
    p=root/(tag+".hlsl");p.write_text(source,encoding="utf8")
    result=[]
    for suffix,entrypoint,side in (("vert","gt_vs_main","outputs"),("frag","gt_fs_main","inputs")):
        binary=root/(tag+"."+suffix+".spv")
        subprocess.run(["glslangValidator","-V","-D","--target-env","vulkan1.1","-S",suffix,"-e",entrypoint,"-o",str(binary),str(p)],check=True,capture_output=True)
        subprocess.run(["spirv-val","--target-env","vulkan1.1",str(binary)],check=True,capture_output=True)
        reflection=json.loads(subprocess.check_output(["spirv-cross",str(binary),"--reflect"]))
        rows=reflection.get(side,[])
        need(len(rows)==len({r["location"] for r in rows}),"marker_reflection_duplicate")
        result.append({r["location"]:r["type"] for r in rows})
    return result

def calibration():
    with tempfile.TemporaryDirectory(prefix="gt-route-marker-authored-") as temp:
        root=Path(temp)
        before=compile_pair(FIXTURE,root,"original")
        need(before==[{0:"vec4",3:"vec4"},{3:"vec4"}],"marker_authored_baseline")
        for mask in sorted(MASKS):
            text,loc=instrument(FIXTURE,mask)
            check_interfaces(before,compile_pair(text,root,"mask-"+str(mask)),loc)
    return {"status":"OBSERVED_AUTHORED_TRANSLATED_MARKER_COMPILER_CONTROLS","authored_masks":16,"paired_masks":8,"projected_masks":8,"original_source_acquired":False,"native_camera_marker_observed":False,"original_runtime_keyword_route_verified":False,"production":False,"device":False,"XAPK":False}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--compile-authored",action="store_true")
    args=parser.parse_args()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if not result.wasSuccessful(): raise SystemExit(1)
    if args.compile_authored: print("GT_TRANSLATED_ROUTE_MARKER "+json.dumps(calibration(),sort_keys=True))
