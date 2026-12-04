#!/usr/bin/env python3
"""Source-free regression of record extent and variant signature boundaries."""
import itertools
import json
import struct

# Pinned excerpts: fce7fe2ac6635f9e67e03ea4aa8ec7b462603352 and
# 087d655e618abb9a8a8e773968af877dd413a0fb. Fixture-only budget stubs.
MAX_SEGMENT = 1024 * 1024
MAX_RECORDS = 1024

def records(segments):
    if not segments or any(not isinstance(s, bytes) or len(s) > MAX_SEGMENT for s in segments):
        raise ValueError('Missing or over-budget shader segments')
    table = segments[0]
    if len(table) < 4:
        raise ValueError('Truncated shader program table')
    count = struct.unpack_from('<I', table)[0]
    table_end = 4 + 12 * count
    if count > MAX_RECORDS or table_end > len(table):
        raise ValueError('Unbounded shader program table')
    result = []
    for index in range(count):
        offset, length, segment = struct.unpack_from('<III', table, 4 + index * 12)
        if segment >= len(segments) or length == 0 or offset + length > len(segments[segment]):
            raise ValueError('Invalid shader program segment/range')
        if segment == 0 and offset < table_end:
            raise ValueError('Shader program overlaps entry table')
        result.append((segment, segments[segment][offset:offset + length]))
    return result

def stage_variants(program):
    legacy = program.get('m_SubPrograms', [])
    player = program.get('m_PlayerSubPrograms', [])
    if legacy and any(player):
        raise ValueError('Both editor and player program tables populated; explicit choice required')
    if legacy:
        return [(None, i, v) for i, v in enumerate(legacy)]
    return [(bucket, i, v) for bucket, values in enumerate(player) for i, v in enumerate(values)]

def variant_key(metadata):
    return tuple((key, json.dumps(metadata.get(key), sort_keys=True)) for key in (
        'm_ShaderHardwareTier', 'm_KeywordIndices', 'm_GlobalKeywordIndices', 'm_LocalKeywordIndices'))

def table(rows, suffix=b''):
    return struct.pack('<I', len(rows)) + b''.join(struct.pack('<III', *r) for r in rows) + suffix

def main():
    cases = 0
    # Independent fixture oracle starts from authored bytes rather than parsed offsets.
    for n, m, reverse, order in itertools.product(range(1,9),range(1,9),(False,True),itertools.permutations(range(3))):
        payloads = [bytes([31+i])*k for i,k in enumerate((n,m,n+m))]
        segs = [b'prefix'+payloads[0], b'x'+payloads[1]+b'y', payloads[2]+b'tail']
        if reverse:
            segs.reverse()
        mapped = [((0 if i==2 else 6 if i==0 else 1),len(payloads[i]),(2-i if reverse else i)+1) for i in range(3)]
        expected = [(mapped[i][2], payloads[i]) for i in order]
        assert records([table([mapped[i] for i in order])]+segs)==expected
        cases += 1
    # exact duplicates and overlapping ranges are admitted by this helper;
    # aliases are not separate evidence of unique shader programs.
    assert records([table([(0,4,1),(0,4,1),(2,4,1)]),b'abcdef']) == [(1,b'abcd'),(1,b'abcd'),(1,b'cdef')]
    assert records([table([(16,4,0)],b'abcd')])==[(0,b'abcd')]
    bad = [[], [b'abc'], [struct.pack('<I',2)], [table([(0,1,1)])], [table([(0,0,1)]),b'a'], [table([(0,2,1)]),b'a'], [table([(15,1,0)],b'abc')]]
    for x in bad:
        try: records(x)
        except ValueError: pass
        else: raise AssertionError('invalid table accepted')
    key = {'m_KeywordIndices':[1,2], 'm_ShaderHardwareTier':1}
    assert variant_key(key)!=variant_key({**key,'m_KeywordIndices':[2,1]})
    assert variant_key(key)==variant_key({**key,'m_GlobalKeywordIndices':None})
    assert variant_key(key)==variant_key({**key,'m_BlobIndex':31})
    assert stage_variants({'m_PlayerSubPrograms':[[key],[],[key]]})==[(0,0,key),(2,0,key)]
    try: stage_variants({'m_SubPrograms':[key], 'm_PlayerSubPrograms':[[key]]})
    except ValueError: pass
    else: raise AssertionError('mixed tables accepted')
    print(json.dumps({'record_cases':cases,'record_rejections':len(bad),'same_segment_zero_payload':True,'record_alias_and_partial_overlap_accepted':True,'keyword_order_sensitive':True,'missing_null_signature_equivalent':True,'blob_index_excluded_from_signature':True,'sparse_bucket_identity_preserved':True,'mixed_table_rejected':True,'original_source':False,'dxbc_validation':False,'gpu':False},sort_keys=True))

if __name__=='__main__': main()
