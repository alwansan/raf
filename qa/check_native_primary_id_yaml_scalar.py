"""Exact source fragments and independent authored YAML scalar regression."""
import re,json,yaml,types
def need(ok,reason):
    if not ok:raise ValueError(reason)

class UniqueLoader(yaml.BaseLoader):
    def compose_node(self,parent,index):
        need(not self.check_event(yaml.AliasEvent),"yaml_alias_unsupported")
        return super().compose_node(parent,index)
    def construct_mapping(self,node,deep=False):
        d={}
        for k,v in node.value:
            key=self.construct_object(k,deep=deep)
            need(type(key) is str and key not in d,"duplicate_or_invalid_yaml_key")
            d[key]=self.construct_object(v,deep=deep)
        return d

def integer(raw):
    need(type(raw) is str and re.fullmatch(r"-?(0|[1-9][0-9]{0,18})",raw),"pointer_integer")
    v=int(raw)
    need(-(1<<63)<=v<(1<<63) and str(v)==raw,"pointer_integer")
    return v


fanout=types.SimpleNamespace(UniqueLoader=UniqueLoader,integer=integer)
def verify_main_id(meta,row):
    """Require an exact parsed native-importer primary object ID, not a text mention."""
    g=row.get("guid");fid=row.get("fileId")
    need(type(g) is str and re.fullmatch("[0-9a-f]{32}",g) is not None
         and type(fid) is int and fid==18700000,"source_native_identity")
    need(type(meta) is str and len(meta)<=1024*1024 and "\x00" not in meta,"native_meta_extent")
    data=yaml.load(meta,Loader=fanout.UniqueLoader)
    need(type(data) is dict and data.get("guid")==g,"native_meta_guid")
    importer=data.get("NativeFormatImporter")
    need(type(importer) is dict and "TextureImporter" not in data,"native_meta_importer")
    actual=importer.get("mainObjectFileID")
    need(type(actual) is int and actual==fid,"native_meta_primary_id")
    return actual


def proposed(meta,row):
    g=row.get('guid');fid=row.get('fileId')
    need(type(g) is str and re.fullmatch('[0-9a-f]{32}',g) is not None and type(fid) is int and fid==18700000,'source_native_identity')
    need(type(meta) is str and len(meta)<=1024*1024 and '\x00' not in meta,'native_meta_extent')
    data=yaml.load(meta,Loader=UniqueLoader)
    need(type(data) is dict and data.get('guid')==g,'native_meta_guid')
    importer=data.get('NativeFormatImporter')
    need(type(importer) is dict and 'TextureImporter' not in data,'native_meta_importer')
    root=yaml.compose(meta,Loader=yaml.SafeLoader)
    def find(node,key):
        need(isinstance(node,yaml.MappingNode),'native_meta_primary_id')
        values=[v for k,v in node.value if isinstance(k,yaml.ScalarNode) and k.value==key]
        need(len(values)==1,'native_meta_primary_id')
        return values[0]
    n=find(find(root,'NativeFormatImporter'),'mainObjectFileID')
    need(isinstance(n,yaml.ScalarNode) and n.tag=='tag:yaml.org,2002:int' and n.style is None and n.value==str(fid),'native_meta_primary_id')
    need(integer(importer.get('mainObjectFileID'))==fid,'native_meta_primary_id')
    return fid

G='abcdef0123456789abcdef0123456789';row=dict(guid=G,fileId=18700000)
base='fileFormatVersion: 2\nguid: '+G+'\nNativeFormatImporter:\n  mainObjectFileID: 18700000\n'
cases=[('canonical',base,row,True),('crlf',base.replace('\n','\r\n'),row,True),('comment',base.replace('18700000\n','18700000 # primary\n'),row,True),('single_quoted',base.replace('18700000',"'18700000'"),row,False),('double_quoted',base.replace('18700000','"18700000"'),row,False),('plus',base.replace('18700000','+18700000'),row,False),('leading_zero',base.replace('18700000','018700000'),row,False),('underscore',base.replace('18700000','18_700_000'),row,False),('hex',base.replace('18700000',hex(18700000)),row,False),('float',base.replace('18700000','18700000.0'),row,False),('wrong',base.replace('18700000','2800000'),row,False),('missing',base.replace('  mainObjectFileID: 18700000\n','  userData: 18700000\n'),row,False),('duplicate_id',base+'  mainObjectFileID: 18700000\n',row,False),('duplicate_guid',base+'guid: '+G+'\n',row,False),('alias',base.replace('fileFormatVersion: 2','fileFormatVersion: &id 18700000').replace('mainObjectFileID: 18700000','mainObjectFileID: *id'),row,False),('wrong_importer',base.replace('NativeFormatImporter','TextureImporter'),row,False),('both_importers',base+'TextureImporter: {}\n',row,False),('wrong_guid',base.replace(G,'a'*32),row,False),('wrong_expected_type',base,dict(guid=G,fileId='18700000'),False),('explicit_string_tag',base.replace('18700000','!!str 18700000'),row,False),('null',base.replace('18700000','null'),row,False)]
rows=[]
for name,meta,r,expected in cases:
    def run(f):
        try:return f(meta,r)==18700000
        except (ValueError,yaml.YAMLError):return False
    a,b=run(verify_main_id),run(proposed)
    assert b==expected,(name,a,b,expected)
    rows.append(dict(case=name,old_accept=a,proposed_accept=b,expected=expected))
assert all(not x['old_accept'] for x in rows)
print(json.dumps(dict(pyyaml=yaml.__version__,controls=len(rows),passed=len(rows),old_scalar_type=type(yaml.load(base,Loader=UniqueLoader)['NativeFormatImporter']['mainObjectFileID']).__name__,rows=rows)))
