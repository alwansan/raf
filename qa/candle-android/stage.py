from pathlib import Path
import hashlib, os, shutil
import UnityPy
from scripts.gt_smoke34_source_bound_shader import recover, CANDLE_STATUS

root = Path(os.environ['RUNNER_TEMP'])/'t3-original-emitter'
zip2 = Path('zip2-source')
dest = root.parent/'private-candle'
result = recover(root,zip2/'RAFT_FILE_MANIFEST.tsv',dest,candle16=True)
assert result['status']==CANDLE_STATUS
assets = UnityPy.load(str(root/'Raft_Data/sharedassets0.assets')).file
m = assets.objects[291].read()
assert m.m_Name=='Glow_Candle' and m.m_Shader.m_FileID==0 and m.m_Shader.m_PathID==2417 and not m.m_ValidKeywords
props = m.m_SavedProperties
tex = dict(props.m_TexEnvs)['_MainTex']
assert (tex.m_Texture.m_FileID,tex.m_Texture.m_PathID,tex.m_Scale.x,tex.m_Scale.y,tex.m_Offset.x,tex.m_Offset.y)==(0,353,1,1,0,0)
assert [dict(props.m_Floats)[k] for k in ('_InvFade','_TransitionDistance','_Falloff','_EmissiveMultiplier')]==[1,75,.5,1]
c = dict(props.m_Colors)['_TintColor']
assert (c.r,c.g,c.b,c.a)==(1,1,1,1)
t = assets.objects[353].read()
assert (t.m_Width,t.m_Height,t.m_TextureFormat,t.m_MipCount,t.m_ColorSpace)==(64,64,4,7,1)
with (zip2/'Raft/Raft_Data/sharedassets0.assets.resS/part-00000').open('rb') as f:
    f.seek(t.m_StreamData.offset)
    raw = f.read(t.m_StreamData.size)
assert hashlib.sha256(raw).hexdigest()=='7120d29a22dd998b8d69f3bb0ca561ab7b595aacede42949bea06b5c0e523106'
out = Path('tiny/Assets/Resources')
(out/'mask.bytes').write_bytes(raw)
shutil.copyfile(dest/'candle16-original.shader',out/'glow.shader')
print('RAFT_CANDLE_SOURCE material=true texture=true mips=7')
