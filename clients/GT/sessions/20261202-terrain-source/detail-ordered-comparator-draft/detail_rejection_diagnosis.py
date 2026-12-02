"""Diagnostic-only fixed counts for rejected DetailPrototype export documents.

No normalization is relaxed. Never publish YAML keys outside the reviewed
schema, paths, values, identifiers, GUIDs, exception messages or raw digests.
"""
from collections import Counter
import yaml
import detail_yaml_adapter as y
from detail_ordered_comparator import binary32, documents, require
from detail_export_identity import join, output_kind

FIELDS = tuple(sorted(y.FIELDS))
LEAVES = tuple(k+'.'+c for k in y.COLORS for c in y.CHANNELS)+y.FLOATS+y.INTS+('prototype','prototypeTexture')


def inspect_list(project, ptr):
    stage='terrain_file_unproven'
    try:
        path=y.helper.file_for_guid(project,ptr[0],{'.asset'})
        raw=y.safe_bytes(path,y.MAX_YAML)
        stage='terrain_native_document_unproven'
        y.helper.doc_body(path,156,ptr[1],'TerrainData')
        require(y.safe_bytes(path,y.MAX_YAML)==raw)
        text=raw.decode('utf-8-sig')
        hs=list(y.helper.DOC.finditer(text))
        hits=[i for i,h in enumerate(hs) if int(h[2])==ptr[1]]
        require(len(hits)==1)
        i=hits[0]
        stage='terrain_yaml_node_unproven'
        root=y.mapping(y.strict_node(text[hs[i].end():hs[i+1].start() if i+1<len(hs) else len(text)]))
        require(set(root)=={'TerrainData'})
        body=y.mapping(root['TerrainData'])
        stage='detail_database_unproven'
        db=y.mapping(body['m_DetailDatabase'])
        stage='detail_list_unproven'
        v=db['m_DetailPrototypes']
        require(isinstance(v,yaml.SequenceNode) and len(v.value)<=4096)
        return 'list_observed',v.value
    except Exception:
        return stage,None


def classify_value(node, expected, parse, compare):
    try:
        actual=parse(node)
        return 'equal' if compare(actual,expected) else 'drift'
    except Exception:
        return 'representation_unproven'


def classify_pointer(node, expected, terrain, physical):
    try:
        actual=y.pointer(node)
    except Exception:
        return 'pointer_representation_unproven'
    if expected is None:
        return 'equal' if actual is None else 'nonnull_drift'
    if actual is None:
        return 'null_drift'
    if expected not in physical:
        return 'target_output_unproven'
    want=physical[expected]
    if actual==(('local',want[1],0) if want[0]==terrain[0] else want):
        return 'equal'
    if actual[0]=='local':
        return 'local_pointer_drift'
    if actual[:2]==want[:2]:
        return 'external_type_or_representation_drift'
    if actual in physical.values():
        return 'other_admitted_target_drift'
    return 'external_pointer_drift'


def observe_row(node, source, terrain, physical, row_states, field_states, extras, serialized_version=None):
    try:
        row=y.mapping(node)
    except Exception:
        row_states['mapping_unproven']+=1
        for k in LEAVES:field_states[k]['row_mapping_unproven']+=1
        return
    missing=set(FIELDS)-set(row)
    extra=set(row)-set(FIELDS)
    extras['missing_known_top_fields']+=len(missing)
    extras['extra_top_fields']+=len(extra)
    extras['serializedVersion_present']+=int('serializedVersion' in extra)
    extras['other_extra_top_fields']+=len(extra-{'serializedVersion'})
    if serialized_version is not None:
        state=classify_value(row['serializedVersion'],serialized_version,y.integer,lambda a,b:a==b) if 'serializedVersion' in row else 'missing'
        extras['serialized_version_'+state]+=1
    row_states['exact_keys' if not missing and not extra else 'key_set_drift']+=1
    for k in y.COLORS:
        try:
            color=y.mapping(row[k])
            extras['extra_color_fields']+=len(set(color)-set(y.CHANNELS))
            extras['missing_color_fields']+=len(set(y.CHANNELS)-set(color))
        except Exception:
            for c in y.CHANNELS:field_states[k+'.'+c]['parent_unproven']+=1
            continue
        for c in y.CHANNELS:
            s=classify_value(color[c],source[k][c],y.floating,lambda a,b:binary32(a)==binary32(b)) if c in color else 'missing'
            field_states[k+'.'+c][s]+=1
    for k in y.FLOATS:
        field_states[k][classify_value(row[k],source[k],y.floating,lambda a,b:binary32(a)==binary32(b)) if k in row else 'missing']+=1
    for k in y.INTS:
        field_states[k][classify_value(row[k],source[k],y.integer,lambda a,b:a==b) if k in row else 'missing']+=1
    for k in ('prototype','prototypeTexture'):
        field_states[k][classify_pointer(row[k],source[k],terrain,physical) if k in row else 'missing']+=1


def diagnose(source,targets,tr,w1,b02,project,serialized_version=None):
    try:
        normalized,total=documents(source)
        require(set(targets)=={v[2] for rows in normalized.values() for v in rows})
        terrain,textures=join(tr,w1,b02,set(normalized),set(targets),y.helper)
        physical={}
        for k,p in textures.items():
            try:
                path=y.helper.file_for_guid(project,p[0],{'.asset','.png','.tga','.jpg','.jpeg','.dds','.exr'})
                require(y.strict_meta(path).get('guid')==p[0])
                if output_kind(project,p,y.helper,y.strict_meta) in ('native_texture_document','png_texture_importer'):
                    physical[k]=p
            except Exception:
                pass
        docs=Counter()
        rows=Counter()
        extras=Counter()
        fields={k:Counter() for k in LEAVES}
        source_rows=dict(source)
        aligned=0
        for key,ptr in terrain.items():
            state,values=inspect_list(project,ptr)
            if values is None:
                docs[state]+=1
                continue
            expected=source_rows[key]
            if len(values)!=len(expected):
                docs['list_length_drift']+=1
                continue
            docs['empty_list_equal' if not values else 'nonempty_list_length_equal']+=1
            aligned+=len(values)
            for node,src in zip(values,expected):
                observe_row(node,src,ptr,physical,rows,fields,extras,serialized_version)
        require(sum(docs.values())==len(source) and aligned<=total and sum(rows.values())==aligned)
        require(all(sum(v.values())==aligned for v in fields.values()))
        return dict(status='OBSERVED_DETAIL_FIELD_DIAGNOSTICS',source_documents=len(source),
                    source_entries=total,aligned_entries=aligned,document_states=dict(docs),
                    row_key_states=dict(rows),known_field_states={k:dict(v) for k,v in fields.items()},
                    shape_counts=dict(extras),physical_targets=len(physical),
                    diagnostic_only=True,acceptance_changed=False,raw_private_values_published=False)
    except Exception:
        return dict(status='INCONCLUSIVE_DETAIL_FIELD_DIAGNOSTICS',diagnostic_only=True,
                    acceptance_changed=False,raw_private_values_published=False)
