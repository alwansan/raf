#!/usr/bin/env python3
"""Independent oracle for the authored indirect-dispatch observations."""
import re
import sys
from pathlib import Path

mode, filename = sys.argv[1:]
text = Path(filename).read_text()
assert mode in ("lavapipe", "swiftshader")
devices = re.findall(r"^MID_BACKEND device=(.+) api=([\d.]+)$", text, re.M)
assert len(devices) == 1
assert ("llvmpipe" in devices[0][0] if mode == "lavapipe" else "SwiftShader" in devices[0][0])
cases = [(0,4,2,0),(0,3,1,0),(1,2,1,0),(1,2,1,1),(0,0,4,0),(1,2,0,1),(0,1,4,1)]
rows = re.findall(r"^MID_ROW case=(\d+) buffer=(\d+) bits=([0-9a-f]+)$", text, re.M)
summaries = re.findall(r"^MID_CASE id=(\d+) kernel=(\d+) x0=(\d+) x1=(\d+) selected=(\d+) offset=(\d+) groups=(\d+) changed=(\d+)$", text, re.M)
assert len(rows) == 35 and len(summaries) == 7
total = wrong = stale = wrong_kernel = zeros = 0
for c, (k,x0,x1,s) in enumerate(cases):
    g = (x0,x1)[s]
    count = min(13,g*(8 if k else 4))
    expected = [[7+3*i+41*c+97*b if i<13 else 0xaac00000+(b<<12)+i for i in range(20)] for b in range(4)]
    for i in range(count):
        v = expected[0][i]
        expected[k+1][i] = 5*v+200+2*i if k else 3*v+100+i
    args = [0xbadc0000+i for i in range(12)]
    args[2:5] = [x0,1,1]
    args[6:9] = [x1,1,1]
    expected.append(args)
    assert tuple(map(int,summaries[c])) == (c,k,x0,x1,s,24 if s else 8,g,count)
    for b, values in enumerate(expected):
        got_c,got_b,bits = rows[c*5+b]
        assert (int(got_c),int(got_b)) == (c,b)
        assert len(bits) == len(values)*8
        assert [int(bits[i:i+8],16) for i in range(0,len(bits),8)] == values
    wrong += count != min(13,(x0,x1)[1-s]*(8 if k else 4))
    stale += count != min(13,(1,2)[s]*(8 if k else 4))
    wrong_kernel += count > 0
    zeros += g == 0
    total += count
assert (total,wrong,stale,wrong_kernel,zeros) == (59,7,7,5,2)
assert text.count("MID_PASS cases=7 generator_dispatches=7 indirect_dispatches=7 submissions=7 compute_indirect_barriers=7 descriptor_writes=4 changed=59 measured_words=644 guard_words=238 zero_dispatches=2") == 1
print("MID_VALIDATE_PASS cases=7 rows=35 words=644 wrong_offset_cases=7 stale_argument_cases=7 wrong_kernel_cases=5 zero_dispatches=2 admission=false")
