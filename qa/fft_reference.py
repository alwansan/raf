#!/usr/bin/env python3
"""Independent 4x4 complex FFT reference for future synthetic GPU comparisons.

This module does not load Vulkan, game assets, or Android. It compares a direct
2-D DFT against a separate radix-2 implementation and exports exact reference
values and little-endian floating-point layouts.
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

N = 4
ROOTS = (1+0j, -1j, -1+0j, 1j)
SENTINEL = -99-99j


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fixture():
    # Deliberately not symmetric, not purely real, and not all integer.
    # All intermediate values are dyadic fractions.
    return [
        [complex(1+2*x+5*y+x*y+x*x, 3-3*x+2*y+x*y*y)/8
         for x in range(N)]
        for y in range(N)
    ]


def direct_row(row, k):
    return sum((value * ROOTS[(k*x) % N] for x, value in enumerate(row)), 0j)


def direct_2d(grid, k, l, inverse=False):
    sign = -1 if inverse else 1
    return sum((grid[y][x] * ROOTS[(sign*(k*x+l*y)) % N]
                for y in range(N) for x in range(N)), 0j)


def butterfly4(v, inverse=False):
    # Independent from direct summation. Radix-2 DIT on even/odd samples.
    a, b, c, d = v
    e0, e1 = a+c, a-c
    o0, o1 = b+d, b-d
    twiddled = (1j if inverse else -1j) * o1
    return [e0+o0, e1+twiddled, e0-o0, e1-twiddled]


def separable(grid, inverse=False):
    intermediate = [butterfly4(row, inverse) for row in grid]
    columns = [butterfly4([intermediate[y][k] for y in range(N)], inverse)
               for k in range(N)]
    final = [[columns[k][l] for k in range(N)] for l in range(N)]
    return intermediate, final


def flatten(grid):
    require(len(grid) == N and all(len(row) == N for row in grid), "bad shape")
    return [z for row in grid for z in row]


def mismatch(actual, expected):
    a, b = flatten(actual), flatten(expected)
    return sum(not (math.isfinite(x.real) and math.isfinite(x.imag) and x == y)
               for x, y in zip(a, b))


def packed(grid, code):
    values = [c for z in flatten(grid) for c in (z.real, z.imag)]
    raw = struct.pack("<" + code * len(values), *values)
    require(list(struct.unpack("<" + code * len(values), raw)) == values,
            "reference loses precision in " + code)
    return raw


def transpose(grid):
    return [[grid[x][y] for x in range(N)] for y in range(N)]


def verify():
    source = fixture()
    rows = [[direct_row(source[y], k) for k in range(N)] for y in range(N)]
    result = [[direct_2d(source, k, l) for k in range(N)] for l in range(N)]
    fast_rows, fast_result = separable(source)
    require(mismatch(fast_rows, rows) == 0, "row FFT differs from direct DFT")
    require(mismatch(fast_result, result) == 0, "2-D FFT differs from direct DFT")
    require(result[0][0] == sum(flatten(source)), "DC differs from input sum")
    _, recovered = separable(result, inverse=True)
    recovered = [[z/(N*N) for z in row] for row in recovered]
    require(mismatch(recovered, source) == 0, "inverse FFT does not recover input")

    # An analytically known impulse anchors the sign and both axes.
    impulse = [[0j]*N for _ in range(N)]
    impulse[2][1] = 1+0j
    _, spectrum = separable(impulse)
    require(spectrum[0][1] == -1j and spectrum[1][0] == -1+0j
            and spectrum[1][1] == 1j and spectrum[0][3] == 1j,
            "impulse sign or axis mismatch")
    require(all(abs(z) == 1 for z in flatten(spectrum)), "impulse magnitude")

    # Sentinel output for a partial second pass. It must be rejected by the
    # complete-output comparator and accepted only as the explicit control.
    require(SENTINEL not in flatten(result), "sentinel collides with output")
    partial = [row[:] for row in result]
    partial[1][2] = SENTINEL
    require(mismatch(partial, result) == 1, "sentinel must reject one pixel")

    bad = {
        "inverse_sign": [[direct_2d(source,k,l,inverse=True) for k in range(N)] for l in range(N)],
        "transpose": transpose(result),
        "channel_swap": [[complex(z.imag,z.real) for z in row] for row in result],
        "row_only": rows,
        "zero_output": [[0j]*N for _ in range(N)],
        "sentinel": partial,
    }
    nonfinite = [row[:] for row in result]
    nonfinite[0][0] = complex(float("nan"),0)
    bad["nonfinite"] = nonfinite
    rejects = {name:mismatch(wrong,result) for name,wrong in bad.items()}
    require(all(count > 0 for count in rejects.values()), "negative control escaped")
    require(rejects["sentinel"] == rejects["nonfinite"] == 1, "bad control count")
    for name,count in rejects.items():
        print("FFT_REFERENCE_CONTROL_REJECTED", name, "pixels="+str(count))

    grids = {"input":source, "first":rows, "second":result, "sentinel":partial}
    layouts = {}
    for fmt,code in (("rg32f","f"),("rg16f","e")):
        layouts[fmt] = {}
        for name,grid in grids.items():
            raw = packed(grid,code)
            layouts[fmt][name] = {"bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest()}
        print("FFT_REFERENCE_FORMAT_EXACT",fmt,"pixels_per_stage=16 channels=2")
    print("FFT_REFERENCE_PASS size=4x4 first_pixels=16 second_pixels=16 inverse_pixels=16 negative_controls=7 gpu_executed=false")
    return {
        "schema":1, "width":N, "height":N, "layout":"row-major real then imaginary",
        "direction":"forward unnormalized", "sentinel_xy":[2,1],
        "grids":{name:[[z.real,z.imag] for z in flatten(grid)] for name,grid in grids.items()},
        "packed_reference":layouts, "negative_controls":rejects,
        "gpu_executed":False, "game_data_used":False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
