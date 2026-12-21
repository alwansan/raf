"""Private depth/mask program proof. No automatically synthesized empty passes."""
from pathlib import Path
import sys
import copy
import recover as original

PROFILES={
    862: ('UltimateWater/Depth/Water Depth','4dd555701404a91a24cb9c0a81b9255a44fd404ff07dda87a4ea38033b3ec043',(2,20,0,5)),
    893: ('UltimateWater/Underwater/Screen-Space Mask','6d8170bba4909d5757b184301038d3594ac0499813925fdb466395b4c7713bd9',(2,10,0,3)),
}


def active_passes(parsed, target):
    data=copy.deepcopy(parsed)
    subs=data['m_SubShaders']
    assert [len(sub['m_Passes']) for sub in subs]==([2,1] if target==862 else [1,1,1])
    empty=subs[0]['m_Passes'].pop(0)
    assert empty['m_Type']==0 and empty['m_ProgramMask']==0 and not empty['m_NameIndices']
    for key in ('progVertex','progFragment','progGeometry','progHull','progDomain','progRayTracing'):
        assert not any(empty[key]['m_PlayerSubPrograms'])
    if target==893:
        subs.pop(0)
    assert all(p['m_ProgramMask']==6 for sub in subs for p in sub['m_Passes'])
    print('RAFT_DEPTH_PROGRAM_ONLY',target,'excluded_empty_slots=1 install=false')
    return data


if __name__=='__main__':
    target=int(sys.argv[3])
    original.TARGETS[target]=PROFILES[target]
    original.recover(Path(sys.argv[1]),Path(sys.argv[2]),target,active_passes)
