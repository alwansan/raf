"""Independent authored Mesh43 readability regression (no game assets).
Pinned parser function excerpts from WM source 1ba5d5ae5b7aa05794c40127fd063a9ccc5e0598.
Do not use as production admission or as a runtime geometry proof.
"""
import re,json
SERIALIZED_MARKER=re.compile(r"(?m)^---[^\n]*$")
SERIALIZED_HEADER=re.compile(r"---[ \t]+!u!([0-9]{1,10})[ \t]+&(-?[0-9]{1,19})(?:[ \t]+(stripped))?[ \t]*")

def full_mesh_document_body(text, fid):
    """Bind a single, non-stripped Mesh document to its exact signed fileID."""
    if type(fid) is not int or fid == 0 or not -(2**63) <= fid < 2**63:
        raise ValueError("wrong_exported_mesh_yaml_identity")
    markers = list(SERIALIZED_MARKER.finditer(text))
    if len(markers) != 1:
        raise ValueError("wrong_exported_mesh_yaml_identity")
    marker = markers[0]
    header = SERIALIZED_HEADER.fullmatch(marker.group())
    if (header is None or int(header[1]) != 43 or int(header[2]) != fid
            or header[3] is not None):
        raise ValueError("wrong_exported_mesh_yaml_identity")
    # Only the canonical optional Unity directives, blank lines and comments
    # may precede this header. Do not erase arbitrary directives or documents.
    seen = set()
    for line in text[:marker.start()].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if re.fullmatch(r"%YAML[ \t]+1\.1[ \t]*", line):
            key = "yaml"
        elif re.fullmatch(r"%TAG[ \t]+!u![ \t]+tag:unity3d\.com,2011:[ \t]*", line):
            key = "tag"
        else:
            raise ValueError("wrong_exported_mesh_yaml_identity")
        if key in seen:
            raise ValueError("wrong_exported_mesh_yaml_identity")
        seen.add(key)
    return text[marker.end():]

def load_mesh_yaml(text, *, document_body=False):
    import yaml
    matrix_fields = {f"e{row}{column}" for row in range(4) for column in range(4)}

    class MeshLoader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
        def construct_mapping(self, node, deep=False):
            # SafeLoader and CSafeLoader normally overwrite a repeated mapping
            # key. A later valid value must not hide conflicting exported
            # vertex/index bytes, channel layout, stream or bind-pose data.
            # Unity's canonical Mesh serialization does not need YAML merges;
            # refuse them rather than permit an implicit override.
            mapping = {}
            for key_node, value in node.value:
                if key_node.tag == 'tag:yaml.org,2002:merge':
                    raise ValueError('mesh_yaml_merge_key_unsupported')
                key = self.construct_object(key_node, deep=deep)
                try:
                    repeated = key in mapping
                except TypeError:
                    raise ValueError('mesh_yaml_unhashable_mapping_key') from None
                if repeated:
                    raise ValueError('mesh_yaml_duplicate_mapping_key')
                if key in ('_typelessdata', 'm_IndexBuffer', 'm_Data', 'm_BoneNameHashes') and isinstance(value, yaml.ScalarNode):
                    value.tag = 'tag:yaml.org,2002:str'
                elif key in matrix_fields and isinstance(value, yaml.ScalarNode) and value.value == "-0":
                    # Unity emits float32 negative zero as "-0". PyYAML treats
                    # that spelling as an integer and would discard its sign.
                    value.tag = 'tag:yaml.org,2002:float'
                mapping[key] = self.construct_object(value, deep=deep)
            return mapping
    if not document_body:
        text = re.sub(r'(?m)^%[^\n]*\n', '', text)
        text = re.sub(r'(?m)^--- !u!43 &[^\n]*', '---', text)
    try:
        document = yaml.load(text, Loader=MeshLoader)
    except yaml.YAMLError:
        if document_body:
            raise ValueError("invalid_exported_mesh_yaml_body") from None
        raise
    if document_body and (type(document) is not dict or set(document) != {"Mesh"}
                          or type(document["Mesh"]) is not dict):
        raise ValueError("wrong_exported_mesh_yaml_identity")
    return document["Mesh"]

def read_flag(text,fid):
    tree=load_mesh_yaml(full_mesh_document_body(text,fid), document_body=True)
    value=tree.get('m_IsReadable')
    if type(value) is bool:
        return value
    if type(value) is int and value in (0,1):
        return bool(value)
    raise ValueError('mesh_readability_schema')

def tests():
    key=('authored',-17);docs={key:(43,None)};xk=key
    try:
        export_readable=docs[xk][1].get("m_IsReadable") in (True,1)
    except AttributeError:
        reproduced=True
    else:
        reproduced=False
    base='%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!43 &-17\nMesh:\n  m_IsReadable: 1\n'
    cases=[]
    for name,text,fid,want in [('true_int',base,-17,True),('false_int',base.replace(': 1\n',': 0\n'),-17,False),('true_bool',base.replace(': 1\n',': true\n'),-17,True),('false_bool',base.replace(': 1\n',': false\n'),-17,False),('missing',base.replace('  m_IsReadable: 1','  m_Name: authored'),-17,'mesh_readability_schema'),('float',base.replace(': 1\n',': 1.0\n'),-17,'mesh_readability_schema'),('string',base.replace(': 1\n',': "1"\n'),-17,'mesh_readability_schema'),('out_of_range',base.replace(': 1\n',': 2\n'),-17,'mesh_readability_schema'),('null',base.replace(': 1\n',': null\n'),-17,'mesh_readability_schema'),('duplicate',base+'  m_IsReadable: 0\n',-17,'mesh_yaml_duplicate_mapping_key'),('wrong_file_id',base,-18,'wrong_exported_mesh_yaml_identity'),('bool_file_id',base,True,'wrong_exported_mesh_yaml_identity'),('wrong_class',base.replace('!u!43','!u!21'),-17,'wrong_exported_mesh_yaml_identity'),('stripped',base.replace('&-17','&-17 stripped'),-17,'wrong_exported_mesh_yaml_identity'),('wrong_root',base.replace('Mesh:','Material:'),-17,'wrong_exported_mesh_yaml_identity'),('extra_doc',base+'--- !u!43 &-18\nMesh:\n  m_IsReadable: 0\n',-17,'wrong_exported_mesh_yaml_identity'),('duplicate_directive',base.replace('%YAML 1.1','%YAML 1.1\n%YAML 1.1'),-17,'wrong_exported_mesh_yaml_identity')]:
        try: got=read_flag(text,fid)
        except ValueError as e:got=str(e)
        cases.append({'name':name,'pass':type(got) is type(want) and got==want})
    assert reproduced and all(x['pass'] for x in cases)
    print(json.dumps({'old_attributeerror_reproduced':reproduced,'tests':len(cases),'passed':sum(x['pass'] for x in cases),'cases':cases}))
if __name__=='__main__':tests()
