"""Check a suspected stage-section shape regression against pinned source code.
Only public-to-project code, authored text, no source shader or private archive.
A successful run reports which actual join sites are correct and reproduces a negative control; NOT a Unity compilation result.
"""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

PINS={
    "scripts/gt_original_921_shaderlab.py":"e20ab22d4d9001508112f558eed0d059785a1537",
    "tools/white_mesh_batch/wm01_direct_multi_pair_compose.py":"03d144be26c647330c9c814fa3788141e7cc5dc9",
    "tools/white_mesh_batch/wm01_direct_multi_unity_stage_guard.py":"e5ac45d078030ce5f27aa5e3a96c2e73cbecbd93",
    "tools/white_mesh_batch/wm01_skybox_compiler_variants.py":"5142fb7087ee210e3f1280ae3aed120588ba204f",
}
def need(ok,reason):
    if not ok:raise ValueError(reason)
def load(root,p):
    data=(root/p).read_bytes()
    need(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==PINS[p],"blob_identity")
    return ast.parse(data)
def selected_module(tree):
    assignments={"TOP_LEVEL","HELPER","GLOBAL","MEMBER","PACKOFFSET"}
    functions={"ordered_buffer","combine_stages"}
    nodes=[]
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in assignments:
            nodes.append(node)
        elif isinstance(node,ast.FunctionDef) and node.name in functions:nodes.append(node)
    need(len(nodes)==len(assignments)+len(functions),"exact_composer_symbols")
    scope={"re":re}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"<pinned composer subset>","exec"),scope)
    return scope["combine_stages"]
def find_join(tree,section_var):
    candidates=[]
    for n in ast.walk(tree):
        if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute) or n.func.attr!="join":continue
        if not isinstance(n.func.value,ast.Constant) or n.func.value.value!="\n" or len(n.args)!=1:continue
        a=n.args[0]
        if not isinstance(a,ast.List) or len(a.elts)!=2:continue
        x,y=a.elts
        if not isinstance(x,ast.Starred) or not isinstance(y,ast.Starred):continue
        def index(z,idx):
            return isinstance(z,ast.Subscript) and isinstance(z.value,ast.Name) and z.value.id==section_var and isinstance(z.slice,ast.Constant) and z.slice.value==idx
        if not index(x.value,0) or not isinstance(y.value,ast.Subscript):continue
        z=y.value
        if not isinstance(z.value,ast.Name) or z.value.id!=section_var or not isinstance(z.slice,ast.Slice):continue
        if not isinstance(z.slice.lower,ast.Constant) or z.slice.lower.value!=1 or z.slice.upper is not None or z.slice.step is not None:continue
        # This spelling [*parts[0],*parts[1:]] is already correct for a triple.
        candidates.append((n,"slice_tail"))
    # Also recognize the erroneous starred stage string [*parts[0],*parts[1]].
    for n in ast.walk(tree):
        if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute) or n.func.attr!="join":continue
        if not isinstance(n.func.value,ast.Constant) or n.func.value.value!="\n" or len(n.args)!=1:continue
        a=n.args[0]
        if not isinstance(a,ast.List) or len(a.elts)!=2 or not all(isinstance(x,ast.Starred) for x in a.elts):continue
        if all(isinstance(x.value,ast.Subscript) and isinstance(x.value.value,ast.Name) and x.value.value.id==section_var and isinstance(x.value.slice,ast.Constant) and x.value.slice.value==i for i,x in enumerate(a.elts)):
            candidates.append((n,"starred_vertex_only"))
    need(len(candidates)==1,"join_expression_count")
    return candidates[0]
def run(root):
    trees={p:load(root,p) for p in PINS}
    composer=selected_module(trees[next(iter(PINS))])
    # Different authored stage bodies and one common declaration.
    vs="Texture2D authoredTexture;\nfloat4 gt_vs_main(){return float4(1,2,3,4);}\n"
    fs="Texture2D authoredTexture;\nfloat4 gt_fs_main(){return float4(5,6,7,8);}\n"
    merged=composer(vs,fs);parts=composer(vs,fs,stage_sections=True)
    need(type(parts) is tuple and len(parts)==3 and type(parts[0]) is list and all(type(x) is str for x in parts[0]) and type(parts[1]) is type(parts[2]) is str,"section_contract")
    need(len(parts[0])==1 and "gt_vs_main" in parts[1] and "gt_fs_main" in parts[2],"fixture")
    # Use the real compiler call's return shape; JSON round trip matches
    # stage-sections.json (tuple becomes list, stage strings stay strings).
    restored=json.loads(json.dumps(parts))
    need(merged=="\n".join([*parts[0],parts[1],parts[2]])=="\n".join([*restored[0],*restored[1:]]),"correct_roundtrip")
    rows=[]
    for p,name,label in ((list(PINS)[1],"sections","pair_compose"),(list(PINS)[2],"parts","stage_guard"),(list(PINS)[3],"parts","skybox_variants")):
        expr,kind=find_join(trees[p],name)
        arg=parts if name=="sections" else restored
        got=eval(compile(ast.Expression(expr),"<pinned join expression>","eval"),{"__builtins__":{}},{name:arg})
        rows.append(dict(site=label,syntax_class=kind,exact_roundtrip=got==merged,contains_vertex="gt_vs_main" in got,contains_fragment="gt_fs_main" in got))
    # A slice-tail join is valid; distinguish it from a single-index expansion.
    # Explicitly compare the known bad form on an authored triple, too.
    bad="\n".join([*parts[0],*parts[1]])
    need(bad!=merged and "gt_fs_main" not in bad,"negative_control")
    need(all(r["exact_roundtrip"]==(r["syntax_class"]=="slice_tail") for r in rows),"actual_join_classification")
    return dict(schema="RAFT_STAGE_JOIN_REGRESSION_V1",pinned_sources=len(trees),section_shape=["shared_list","vertex_string","fragment_string"],
                correct_roundtrip=True,negative_control_reproduced=True,sites=rows,incorrect_sites=sum(not x["exact_roundtrip"] for x in rows),
                original_shader_read=False,unity_compiled=False,original_failure_attribution_verified=False,production=False)
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("expected pinned code checkout")
    print("STAGE_JOIN_REGRESSION "+json.dumps(run(Path(sys.argv[1])),sort_keys=True))
