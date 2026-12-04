"""Diagnose exact source vs actual Android serialized pass-state drift.
Do not emit raw names, values, tags, source text, or unknown schema key names.
A matching ShaderLab reconstruction is diagnostic, not raw or runtime parity.
"""
import copy,json,math
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_multi_layout_import as imp

ROOTS=set("""m_Name m_LOD m_Tags m_ProgramMask m_GpuProgramID gpuProgramID m_ProgramID
rtSeparateBlend rtBlend0 rtBlend1 rtBlend2 rtBlend3 rtBlend4 rtBlend5 rtBlend6 rtBlend7
alphaToMask zClip zTest zWrite culling offsetFactor offsetUnits conservative
fogColor fogMode fogDensity fogStart fogEnd stencilRef stencilReadMask stencilWriteMask
stencilOp stencilOpFront stencilOpBack lighting m_Lighting m_RequireOptions""".split())
CHILDREN=set("name val x y z w srcBlend destBlend srcBlendAlpha destBlendAlpha blendOp blendOpAlpha colMask comp pass fail zFail tags".split())
DIRECTIVES=set("Name Tags Blend BlendOp ColorMask AlphaToMask ZClip ZTest ZWrite Cull Offset Fog Mode Color Density Range Stencil Ref ReadMask WriteMask Comp CompFront CompBack Pass PassFront PassBack Fail FailFront FailBack ZFail ZFailFront ZFailBack Lighting".split())
MISSING=object()

def history():
    imp.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47419264008.json").read_text());q=a["verify"];s=a["stage"]
    direct.need(a["run"]==47419264008 and a["job"]==145343177285 and a["head"]=="22e94abeb912fc246a15c6037c9642074eb6c5a1" and a["conclusion"]=="success" and a["authored_controls"]==62 and a["artifact"]["id"]==15884054390
        and s["status"]==imp.STAGED and s["source_owners_rehashed"] is True and s["multi_state_layout_shader_owner_rehashed"] is True and s["multi_layout_import_run_id"]=="47419264008-1"
        and q["status"]==imp.OBSERVED and q["actual_vulkan_serialization_observed"] is True and q["editor_exit_zero"] is True and q["editor_shader_has_error"] is False and q["editor_vulkan_only"] is True
        and q["imported_properties"]==q["exact_property_rows"]==27 and q["imported_passes"]==q["exact_pass_lod_rows"]==7 and q["pass_topology_exact"] is True
        and q["exact_shader_and_subshader_headers"] is True and q["pass_lod_serialized_equivalence_verified"] is True and q["exact_pass_non_lod_state_rows"]==q["exact_pass_state_and_type_rows"]==0
        and all(q[k] is False for k in ("serialized_layout_exact","full_original_shader_recovered","game_runtime","XAPK","original_payload_exported")),"multi_state_diff_history")

def same(a,b):
    return a is not MISSING and b is not MISSING and imp.packed(a)==imp.packed(b)

def leaf_name(x):
    # Only recognized Unity sentinels are classified; actual identifiers never leave memory.
    if isinstance(x,dict) and set(x)=={"name"}:x=x["name"]
    if x in ("",None,"<noninit>"):return "inactive"
    return "active" if isinstance(x,str) else "unproved"

def leaf_kind(a,b,key):
    if a is MISSING:return "added"
    if b is MISSING:return "removed"
    if key=="name":
        aa,bb=leaf_name(a),leaf_name(b)
        if aa==bb=="inactive":return "inactive_name_representation"
        if aa!=bb:return "name_activity_changed"
        return "active_or_unproved_name_changed"
    if type(a) in (int,float) and type(b) in (int,float):
        if a==b:return "numeric_representation"
        return "numeric_value_changed"
    if type(a) is not type(b):return "type_changed"
    return "value_changed"

def leaf_diff(a,b,path,out):
    if same(a,b):return
    if len(path)>=8:
        out[(".".join(path),"depth_unproved")]+=1;return
    key=path[-1]
    # Treat name records as an atomic value; never walk actual identifiers.
    if key=="name":
        out[(".".join(path),leaf_kind(a,b,key))]+=1;return
    if isinstance(a,dict) and isinstance(b,dict):
        for k in sorted(a.keys()|b.keys()):
            safe=k if k in CHILDREN else "other_field"
            leaf_diff(a.get(k,MISSING),b.get(k,MISSING),path+(safe,),out)
        return
    # Arrays can contain private tags; retain only category/length, never indices or values.
    if isinstance(a,list) and isinstance(b,list):
        out[(".".join(path),"array_length_changed" if len(a)!=len(b) else "array_contents_changed")]+=1;return
    out[(".".join(path),leaf_kind(a,b,key))]+=1

def field_diffs(a,b):
    roots=Counter();leaves=Counter()
    for k in sorted(a.keys()|b.keys()):
        x,y=a.get(k,MISSING),b.get(k,MISSING)
        if same(x,y):continue
        safe=k if k in ROOTS else "other_field"
        roots[safe]+=1
        leaf_diff(x,y,(safe,),leaves)
    return dict(sorted(roots.items())),{f"{p}:{kind}":n for (p,kind),n in sorted(leaves.items())}

def directive_diff(a,b):
    from scripts.w1_depth_shaderlab import render_state
    from tools.white_mesh_batch.wm01_direct_multi_state_layout import safe_error
    def render(x):
        x=copy.deepcopy(x);x["m_LOD"]=0
        return render_state(x,allow_selective_color_mask=True)
    try:
        x,y=render(a),render(b)
    except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:
        return dict(comparable=False,exact=False,reason=safe_error(e),changed_directive_groups=[])
    def group(text):
        rows=defaultdict(list)
        for line in text.splitlines():
            k=line.split(maxsplit=1)[0] if line.strip() else ""
            rows[k if k in DIRECTIVES else "other_directive"].append(line)
        return rows
    gx,gy=group(x),group(y)
    return dict(comparable=True,exact=x==y,changed_directive_groups=sorted(k for k in gx.keys()|gy.keys() if gx.get(k)!=gy.get(k)))

def census(expected,actual):
    before=imp.packed(expected);after=imp.packed(actual)
    es,ass=expected["subshaders"],actual["subshaders"]
    direct.need(len(es)==len(ass) and all(len(x["passes"])==len(y["passes"]) for x,y in zip(es,ass)),"multi_state_diff_topology")
    rows=[]
    for x,y in zip(es,ass):
        for p,q in zip(x["passes"],y["passes"]):
            a,b=p["state"],q["state"]
            roots,leaves=field_diffs(a,b)
            rows.append(dict(pass_type_exact=p["type"]==q["type"],different_root_fields=roots,different_leaf_categories=leaves,shaderlab_directives=directive_diff(a,b)))
    direct.need(len(rows)==7 and imp.packed(expected)==before and imp.packed(actual)==after,"multi_state_diff_population")
    roots=Counter();leaves=Counter();dirs=Counter()
    for row in rows:
        roots.update(row["different_root_fields"]);leaves.update(row["different_leaf_categories"]);dirs.update(row["shaderlab_directives"]["changed_directive_groups"])
    return dict(multi_state_diff_measurement_complete=True,multi_state_diff_per_pass=rows,
        multi_state_diff_root_totals=dict(sorted(roots.items())),multi_state_diff_leaf_totals=dict(sorted(leaves.items())),
        multi_state_diff_directive_comparable=sum(x["shaderlab_directives"]["comparable"] for x in rows),
        multi_state_diff_directive_exact=sum(x["shaderlab_directives"]["exact"] for x in rows),
        multi_state_diff_directive_groups=dict(sorted(dirs.items())),multi_state_diff_input_unchanged=True,
        multi_state_diff_normalized_admission=False,multi_state_diff_runtime_equivalence_verified=False)
