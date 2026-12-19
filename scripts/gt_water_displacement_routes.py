"""Exact two-route displacement shader: prove the source pair really is shared."""
import subprocess

from scripts.gt_runtime_keyword_contract import strict_bundle_route_key
from scripts.gt_verify_921_shader_bundle import verify_routes, unity_vulkan_modules
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms, records

OBJECT_SHA = '2de300f9dbaa78db3ebfbf862e1bb571e77e283ef686d8e0fe00625a146f2eaa'
KEY = '_FADEOUT_ON'
MASKS = {frozenset(), frozenset([KEY])}


def check_routes(parsed, pairs):
    """Permit reuse only with identical linked DXBC and parameter blobs."""
    sub, = parsed['m_SubShaders']
    shader_pass, = sub['m_Passes']
    if len(pairs) != 2:
        raise ValueError('displacement_pair_count')
    for role, field in [('vs','progVertex'),('fs','progFragment')]:
        first, second = [pair[role] for pair in pairs]
        if first['program_ref'] != second['program_ref']:
            raise ValueError('displacement_distinct_programs')
        program = shader_pass[field]
        rows = stage_variants(program)
        if len(rows)!=2 or len({bucket for bucket,_,_ in rows})!=1:
            raise ValueError('displacement_population')
        masks = [strict_bundle_route_key(parsed['m_KeywordNames'], row, MASKS)
                 for _,_,row in rows]
        if masks != [frozenset(), frozenset([KEY])]:
            raise ValueError('displacement_keyword_order')
        params = [program['m_ParameterBlobIndices'][bucket][ordinal] for bucket,ordinal,_ in rows]
        if len(set(params))!=1:
            raise ValueError('displacement_parameter_mismatch')
        for pair, (bucket, ordinal, row) in zip(pairs,rows,strict=True):
            stage=pair[role]
            if (stage['player_bucket'],stage['bucket_ordinal'],stage['original_variant_metadata'])!=(bucket,ordinal,row):
                raise ValueError('displacement_pair_identity')
        a,b=[{k:v for k,v in row.items() if k not in ('m_BlobIndex','m_KeywordIndices')}
             for _,_,row in rows]
        if a!=b:
            raise ValueError('displacement_stage_metadata')


def verify_bundle(path, name, decoder, *, keyword=KEY):
    if not isinstance(keyword,str) or not keyword.isidentifier():
        raise ValueError("invalid_bundle_keyword")
    masks={frozenset(),frozenset([keyword])}
    import UnityPy
    tree, = [o.read_typetree() for o in UnityPy.load(str(path)).objects if o.type.name=='Shader']
    parsed=tree['m_ParsedForm']
    if parsed['m_Name']!=name or list(tree['platforms'])!=[18]:
        raise ValueError('displacement_identity')
    (platform,segments),=list(decoded_platforms(tree))
    if platform!=18:
        raise ValueError('displacement_platform')
    entries=records(segments)
    verify_routes(parsed,entries,engine_routes=[masks],smolv_decoder=str(decoder),
                  expected_counts=(2,),strict_engine=True)
    p=parsed['m_SubShaders'][0]['m_Passes'][0]
    ids={row['m_BlobIndex'] for stage in ('progVertex','progFragment')
         for _,_,row in stage_variants(p[stage])}
    count=0
    for i in ids:
        for data in unity_vulkan_modules(entries[i][1]):
            if data[:4]==b'LOMS':
                data=subprocess.run([str(decoder)],input=data,capture_output=True,check=True,timeout=15).stdout
            subprocess.run(['spirv-val','--target-env','vulkan1.1','-'],input=data,
                           check=True,capture_output=True,timeout=20)
            count+=1
    if count<2:
        raise ValueError('displacement_modules')
    return dict(execution_models=[0,4],all_referenced_spirv_validated=True,
                verified_keyword_masks=2,modules=count)
