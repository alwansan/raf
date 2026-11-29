"""Bind the verified FFT JSON to C expected values and GLSL input constants."""
import hashlib
import json
import math
import pathlib
import sys

source, destination = map(pathlib.Path, sys.argv[1:])
raw = source.read_bytes()
expected_sha = "a3ee962c94d68f1ffae375f70b188786e2e5e5986df849e701d5d4eb777721f8"
if hashlib.sha256(raw).hexdigest() != expected_sha:
    raise ValueError("Reference differs from verified CI artifact")
data = json.loads(raw)
assert data["width"] == data["height"] == 4
assert data["gpu_executed"] is False and data["game_data_used"] is False
assert data["sentinel_xy"] == [2, 1]
grids = data["grids"]
for name in ("input", "first", "second", "sentinel"):
    assert len(grids[name]) == 16
    assert all(len(p) == 2 and all(math.isfinite(x) for x in p) for p in grids[name])
def literal(x):
    return format(float(x), ".9f")
lines = []
for stage in ("first", "second"):
    lines.append("static const float fft_" + stage + "[16][2] = {")
    lines.extend("{" + ",".join(literal(x)+"f" for x in p) + "}," for p in grids[stage])
    lines.append("};")
(destination / "fft_expected.h").write_text("\n".join(lines)+"\n")
values = ",\n".join("vec2("+",".join(literal(x) for x in p)+")" for p in grids["input"])
(destination / "fft_input.glsl").write_text("const vec2 fft_input[16] = vec2[16](\n"+values+"\n);\n")
print("FFT_REFERENCE_BOUND sha256="+expected_sha+" inputs=16 first=16 second=16")
