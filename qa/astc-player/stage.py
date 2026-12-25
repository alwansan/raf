"""Generate the same three synthetic input textures for both clean projects."""
from pathlib import Path
import shutil
import struct
import zlib


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


size = 512
header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
for mode in ("control", "explicit"):
    root = Path(mode)
    (root / "Assets/Editor").mkdir(parents=True)
    (root / "Assets/Resources").mkdir()
    (root / "Packages").mkdir()
    (root / "ProjectSettings").mkdir()
    (root / "Packages/manifest.json").write_text('{"dependencies":{}}')
    (root / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    (root / "ProjectSettings/ProjectSettings.asset").write_text(
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n"
        "  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: RaftQA\n"
        "  productName: ImportProbe\n  m_ActiveColorSpace: 1\n  applicationIdentifier:\n    Android: com.qa.textureprobe\n  AndroidMinSdkVersion: 22\n")
    shutil.copyfile(Path(__file__).with_name("ImportTiming.cs"), root / "Assets/Editor/ImportTiming.cs")
    shutil.copyfile(Path(__file__).with_name("RaftCursorImport.cs"), root / "Assets/Editor/RaftCursorImport.cs")
    (root / "Assets/Texture2D").mkdir()
    pixels = b"".join(b"\0" + bytes((48, 128, 255, y*5))*44 for y in range(44))
    (root / "Assets/Texture2D/MouseCursor_Left.png").write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB",44,44,8,6,0,0,0)) +
        chunk(b"IDAT",zlib.compress(pixels)) + chunk(b"IEND",b""))
    (root / "Assets/Texture2D/MouseCursor.png").write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB",44,44,8,6,0,0,0)) +
        chunk(b"IDAT",zlib.compress(pixels.replace(b"\x30\x80\xff",b"\xff\x80\x30"))) + chunk(b"IEND",b""))
    (root / "mode.txt").write_text(mode)
    for kind in ("Color", "Normal", "Data"):
        rows = bytearray()
        for y in range(size):
            rows.append(0)
            for x in range(size):
                if kind == "Normal":
                    rows.extend((96 + x % 64, 96 + y % 64, 248, 255))
                else:
                    rows.extend((x % 256, y % 256, (x ^ y) % 256, (x + 3*y) % 256))
        (root / ("Assets/Resources/" + kind + ".png")).write_bytes(
            b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
