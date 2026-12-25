from pathlib import Path
import zipfile
import UnityPy
from UnityPy.enums import TextureFormat


def inspect(mode):
    root = Path(mode)
    with zipfile.ZipFile(root / "Probe.apk") as apk:
        env = UnityPy.load(apk.read("assets/bin/Data/data.unity3d"))
    result = {}
    cursors = 0
    for obj in env.objects:
        if obj.type.name != "Texture2D":
            continue
        image = obj.read()
        key = image.m_Name
        if key == "MouseCursor_Left":
            assert (image.m_Width, image.m_Height, image.m_MipCount) == (44,44,1)
            assert image.m_IsReadable and image.m_TextureFormat == TextureFormat.RGBA32
            raw = image.get_image_data()
            assert len(raw)==44*44*4 and raw==(root/"cursor.bin").read_bytes()
            cursors += 1
            print("RAFT_CURSOR_PACKED",mode,"RGBA32",len(raw))
            continue
        if key not in ("Color", "Normal", "Data"):
            continue
        assert key not in result
        assert (image.m_Width, image.m_Height, image.m_MipCount) == (512,512,10)
        raw = image.get_image_data()
        fmt = TextureFormat(image.m_TextureFormat).name
        assert raw
        equal = raw == (root / (key+".bin")).read_bytes()
        print("RAFT_PLAYER_TEXTURE", mode, key, fmt, len(raw), "editor_match", equal, flush=True)
        if mode == "explicit":
            assert fmt.startswith("ASTC") and equal
        result[key] = (fmt,raw)
    assert len(result)==3 and cursors==1
    return result


a, b = inspect("control"), inspect("explicit")
for kind in a:
    assert Path("control",kind+".bin").read_bytes() == Path("explicit",kind+".bin").read_bytes()
    print("RAFT_PLAYER_PARITY",kind,a[kind]==b[kind])
