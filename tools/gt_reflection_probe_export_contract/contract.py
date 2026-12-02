"""Source-free ReflectionProbe field contract; not an export or identity witness."""
import math
from collections import Counter

FLOATS = ("m_IntensityMultiplier", "m_BlendDistance", "m_NearClip", "m_FarClip", "m_ShadowDistance")
INTS = ("m_Mode", "m_RefreshMode", "m_TimeSlicingMode", "m_Resolution", "m_ClearFlags", "m_Importance", "m_Type")
FLAGS = ("m_Enabled", "m_HDR", "m_BoxProjection", "m_RenderDynamicObjects", "m_UseOcclusionCulling")
VECTORS = {"m_BoxSize": ("x", "y", "z"), "m_BoxOffset": ("x", "y", "z"), "m_BackGroundColor": ("r", "g", "b", "a")}
VALUES = (*FLOATS, *INTS, *FLAGS, *VECTORS, "m_CullingMask")
ABSENT = ("m_Intensity", "m_RealtimeTexture")
NULL = ("m_BakedTexture", "m_CustomBakedTexture")
SCOPE = (*VALUES, *ABSENT, *NULL)


def number(v):
    if type(v) not in (int, float) or not math.isfinite(v):
        raise ValueError("numeric_schema")
    return float(v)


def value(k, v):
    if k in FLOATS:
        return number(v)
    if k in INTS and type(v) is int and -(1 << 31) <= v < (1 << 32):
        return v
    if k in FLAGS and type(v) in (int, bool) and v in (0, 1):
        return bool(v)
    if k in VECTORS and isinstance(v, dict) and set(v) == set(VECTORS[k]):
        return tuple(number(v[n]) for n in VECTORS[k])
    if k == "m_CullingMask" and isinstance(v, dict) and set(v) == {"m_Bits"}:
        bits = v["m_Bits"]
        if type(bits) is int and 0 <= bits < (1 << 32):
            return bits
    raise ValueError("unadmitted_schema")


def equal(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, tuple):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    if isinstance(a, float):
        return math.isclose(a, b, rel_tol=2e-6, abs_tol=2e-5)
    return a == b


def exact_null(raw, keys):
    return isinstance(raw, dict) and set(raw) == set(keys) and all(type(raw[k]) is int and raw[k] == 0 for k in keys)


def compare(source, exported):
    """Only fixed statuses; absence is never treated as zero or a null pointer."""
    if not isinstance(source, dict) or not isinstance(exported, dict):
        raise ValueError("document_schema")
    states = {}
    for k in VALUES:
        if k not in source:
            states[k] = "source_missing"
        elif k not in exported:
            states[k] = "export_missing"
        else:
            try:
                left = value(k, source[k])
            except (ValueError, OverflowError):
                states[k] = "source_schema_unknown"
                continue
            try:
                right = value(k, exported[k])
            except (ValueError, OverflowError):
                states[k] = "export_schema_unknown"
                continue
            states[k] = "equal" if equal(left, right) else "drift"
    for k in ABSENT:
        states[k] = "source_presence_drift" if k in source else "export_presence_drift" if k in exported else "absence_equal"
    for k in NULL:
        if not exact_null(source.get(k), ("m_FileID", "m_PathID")):
            states[k] = "source_null_unproven"
        elif not exact_null(exported.get(k), ("fileID",)):
            states[k] = "export_null_unproven"
        else:
            states[k] = "null_equal"
    counts = dict(Counter(states.values()))
    return {"states": states, "counts": counts, "field_contract_matched": counts == {"equal": 21, "absence_equal": 2, "null_equal": 2}, "same_export_mapping_proven": False, "production_integration": False}
