"""Change only the synthetic images and extent of the original W1 draw harness."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

patterns = {
    # Complementary binary images can produce constant min/max output.
    # Keep abrupt transitions and exact endpoints but distinguish each
    # texture, axis, channel and seed even inside the flat regions.
    'edges': ('67,37', '''const uint32_t cell = (x/(5u+texture)+y/(3u+2u*texture)+inputSeed+channel)%2u;
    const uint32_t tag = (x*17u+y*29u+texture*71u+channel*11u+inputSeed*13u)%127u;
    const float delta = float(tag)/1024.f;
    return cell ? 1.f-delta : delta'''),
    'precision': ('83,41', '''float ramp=float((x+3u*y+7u*texture+channel+inputSeed)%64u)/65536.f;
    return (x%3u==0u) ? ramp : ((x%3u==1u) ? 1.f-ramp : .5f+ramp)''')
}
mode = sys.argv[1]
extent, value = patterns[mode]
w,h = map(int,extent.split(','))
source = Path('scripts/w1_depth_raster_vulkan.cpp').read_text()
anchor = '    const float t=float((x*17u'
start = source.index(anchor)
end = source.index('\n}',start)
assert source.count(anchor)==source.count('uint32_t w=31,h=19;')==1
source = source[:start]+'    '+value+';'+source[end:]
source = source.replace('uint32_t w=31,h=19;',f'uint32_t w={w},h={h};')
with tempfile.TemporaryDirectory() as d:
    cpp,runner,report = [Path(d)/n for n in ('edges.cpp','draw','report.json')]
    cpp.write_text(source)
    subprocess.run(['g++','-O2','-std=c++17',str(cpp),'-lvulkan','-o',str(runner)],check=True)
    run = subprocess.run([sys.executable,'-m','scripts.w1_depth_raster_numeric','--source','owners',
                          '--runner',str(runner),'--out',str(report)],stdout=subprocess.DEVNULL,timeout=600)
    data = json.loads(report.read_text())
    rows = data.get('rows',[])
    print('RAFT_EDGE_RESULT',mode,data.get('executed'),data.get('equal_pairs'),data.get('failure_type'))
    for index,row in enumerate(rows):
        missed = [k for k,v in row.get('negative_controls_detected',{}).items() if not v]
        if missed:
            print('RAFT_EDGE_MISSED pass_index',index,'mutations',missed,flush=True)
        if not row.get('all_selected_equal'):
            print('RAFT_EDGE_DIAG',row.get('phase'),row.get('failure_type'),row.get('failure_category'))
    run.check_returncode()
    assert len(rows)==9
    for row in rows:
        assert len(row['negative_controls_detected'])==4 and all(row['negative_controls_detected'].values())
        assert len(row['scenarios'])==3
        for scene in row['scenarios']:
            assert (scene['width'],scene['height'])==(w,h)
            assert scene['within_tolerance'] and scene['vulkan_validation_errors']==0
    print('RAFT_EDGE_PASS',mode,'draw_pairs=27 mutations_detected=36 android_rendered=false')
