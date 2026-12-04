#!/usr/bin/env python3
"""Source-free boundary fixtures; exact functional excerpts from GT blob
04e0d8e6f89794247b6d4c0a8ebdd558b724f20a. No actual shader or compiler.
"""
import json
import re

IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z')
_TYPE = r'(?:Texture\w*(?:\s*<[^;{}>]+>)?|SamplerState|SamplerComparisonState)'
RESOURCE = re.compile(r'\b(' + _TYPE + r')\s+([A-Za-z_]\w*)\s*:\s*register\s*\(\s*([ts])(\d+)\s*(?:,\s*space0\s*)?\)\s*;')
_START = re.compile(r'\b(' + _TYPE + r')\s+([A-Za-z_]\w*)\s*(?=[:;\[])')
_UNREGISTERED = re.compile(r'\b(' + _TYPE + r')\s+([A-Za-z_]\w*)\s*;')
_COMMENT_OR_STRING = re.compile(r'//[^\r\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\\r\n])*"')

def mask_noncode(source):
    if not isinstance(source, str):
        raise ValueError('resource_source_not_text')
    return _COMMENT_OR_STRING.sub(lambda m: re.sub(r'[^\r\n]', ' ', m[0]), source)

def registered_resources(source, *, allow_unregistered=False):
    masked = mask_noncode(source)
    matches, symbols, translated = [], set(), set()
    for start in _START.finditer(masked):
        match = RESOURCE.match(masked, start.start())
        if match is None:
            if allow_unregistered and _UNREGISTERED.match(masked, start.start()):
                if start[2] in symbols:
                    raise ValueError('duplicate_translated_resource_symbol')
                symbols.add(start[2])
                continue
            raise ValueError('unsupported_texture_sampler_declaration_or_register_space')
        expected = 't' if match[1].startswith('Texture') else 's'
        if match[3] != expected:
            raise ValueError('resource_register_class_mismatch')
        key = (match[3], int(match[4]))
        if match[2] in symbols or key in translated:
            raise ValueError('duplicate_translated_resource_symbol_or_slot')
        symbols.add(match[2])
        translated.add(key)
        matches.append(match)
    return matches

def texture_sampler_bindings(source, common, names, resources):
    def insert(lane, slot, name, sampler):
        if (type(slot) is not int or slot < 0 or slot in lane
                or type(name) is not str or not IDENT.fullmatch(name)
                or type(sampler) is not int):
            raise ValueError('invalid_or_duplicate_original_texture_slot')
        lane[slot] = (name, sampler)

    textures, overrides = {}, {}
    for item in common['m_TextureParams']:
        key = item['m_NameIndex']
        if type(key) is not int or key not in names:
            raise ValueError('original_texture_name_index_missing')
        insert(textures, item['m_Index'], names[key], item['m_SamplerIndex'])
    for item in resources:
        if item['kind'] == 0:
            insert(overrides, item['index'], item['name'], item['extra_value'])
    textures.update(overrides)
    bindings, used, target_names = [], set(), set()
    for match in registered_resources(source):
        symbol, kind = match[2], match[3]
        slot_match = re.fullmatch(kind + r'(\d+)', symbol)
        if slot_match is None:
            raise ValueError('original_texture_or_sampler_slot_missing')
        slot = int(slot_match[1])
        candidates = ([textures[slot][0]] if slot in textures else []) if kind == 't' else [
            name for name, sampler in textures.values() if sampler == slot]
        if len(candidates) != 1 or (kind, slot) in used:
            raise ValueError('original_texture_or_sampler_binding_ambiguous')
        name = candidates[0]
        target = name if kind == 't' else 'sampler' + name
        if target in target_names:
            raise ValueError('original_resource_symbol_collision')
        used.add((kind, slot))
        target_names.add(target)
        bindings.append({'kind': kind, 'slot': slot, 'source_texture_name': name})
    return bindings

def main():
    def common(*rows):
        return {'m_TextureParams': [{'m_Index':slot,'m_NameIndex':name,'m_SamplerIndex':sampler} for slot,name,sampler in rows]}
    def tex(slot,reg,typ='Texture2DArray<float4>',space=''):
        return f'{typ} t{slot} : register(t{reg}{space});'
    def samp(slot,reg):
        return f'SamplerState s{slot} : register(s{reg});'
    def result(kind,slot,name):
        return dict(kind=kind,slot=slot,source_texture_name=name)
    names={1:'_ArrayA',2:'_ArrayB',3:'sampler_ArrayA'}
    valid=0; rejected={}
    # Original slot encoded in the symbolic name, not the translated register.
    for t in range(8):
        for s in range(8):
            for tr in (0,5,17):
                for sr in (0,6,19):
                    src=tex(t,tr,space=', space0')+'\n'+samp(s,sr)
                    assert texture_sampler_bindings(src,common((t,1,s)),names,[])==[result('t',t,'_ArrayA'),result('s',s,'_ArrayA')]
                    valid+=1
    def ok(src,c,rs,want):
        nonlocal valid
        assert texture_sampler_bindings(src,c,names,rs)==want
        valid+=1
    def bad(label,src,c,rs,want):
        try: texture_sampler_bindings(src,c,names,rs)
        except ValueError as e:
            assert str(e)==want,(label,str(e),want)
            rejected[label]=str(e)
        else: raise AssertionError(label+' accepted')
    shared=common((0,1,7),(1,2,7))
    # The same original sampler index may be used by more than one texture.
    ok(tex(0,0)+tex(1,1),shared,[],[result('t',0,'_ArrayA'),result('t',1,'_ArrayB')])
    bad('shared_sampler',tex(0,0)+tex(1,1)+samp(7,2),shared,[],'original_texture_or_sampler_binding_ambiguous')
    # Even a metadata-only unused texture makes the sampler ambiguous.
    bad('shared_sampler_unused_metadata',tex(0,0)+samp(7,2),shared,[],'original_texture_or_sampler_binding_ambiguous')
    ok(tex(0,4)+samp(2,6),common((0,1,7)),[dict(kind=0,index=0,name='_ArrayB',extra_value=2)],[result('t',0,'_ArrayB'),result('s',2,'_ArrayB')])
    ok('// Texture2D t99 : register(t99);\n'+tex(0,0),common((0,1,7)),[],[result('t',0,'_ArrayA')])
    bad('descriptor_array','Texture2DArray<float4> t0[2] : register(t0);',common((0,1,7)),[],'unsupported_texture_sampler_declaration_or_register_space')
    bad('nonzero_space',tex(0,0,space=', space1'),common((0,1,7)),[],'unsupported_texture_sampler_declaration_or_register_space')
    bad('non_slot_symbol','Texture2DArray<float4> arbitrary : register(t0);',common((0,1,7)),[],'original_texture_or_sampler_slot_missing')
    bad('missing_original_texture',tex(3,0),common((0,1,7)),[],'original_texture_or_sampler_binding_ambiguous')
    bad('missing_original_sampler',samp(3,0),common((0,1,7)),[],'original_texture_or_sampler_binding_ambiguous')
    bad('duplicate_common_slot',tex(0,0),common((0,1,7),(0,2,8)),[],'invalid_or_duplicate_original_texture_slot')
    bad('duplicate_override_slot',tex(0,0),common((0,1,7)),[dict(kind=0,index=0,name='_ArrayA',extra_value=7),dict(kind=0,index=0,name='_ArrayB',extra_value=8)],'invalid_or_duplicate_original_texture_slot')
    bad('translated_register_collision',tex(0,0)+tex(1,0),shared,[],'duplicate_translated_resource_symbol_or_slot')
    bad('wrong_register_class','Texture2DArray<float4> t0 : register(s0);',common((0,1,7)),[],'resource_register_class_mismatch')
    bad('target_name_collision',tex(0,0)+tex(1,1)+samp(7,0),common((0,1,7),(1,3,8)),[],'original_resource_symbol_collision')
    bad('missing_name_index',tex(0,0),common((0,99,7)),[],'original_texture_name_index_missing')
    print(json.dumps(dict(valid_fixtures=valid,rejection_fixtures=len(rejected),rejections=rejected,actual_source=False,actual_compiler=False,gpu=False),sort_keys=True))

if __name__=='__main__': main()
