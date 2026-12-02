"""Scoped empty TerrainData holes comparison; no source loading or export."""
import yaml

FIELDS = ("m_Holes", "m_HolesLOD")
SOURCE_EMPTY = frozenset(("reader_array_empty", "byte_array_empty"))
STRING_TAG = "tag:yaml.org,2002:str"


def source_state(heightmap, key):
    if not isinstance(heightmap, dict):
        return "source_parent_unproven"
    if key not in heightmap:
        return "source_field_absent"
    value = heightmap[key]
    if type(value) in (list, tuple):
        return "reader_array_nonempty" if value else "reader_array_empty"
    if type(value) in (bytes, bytearray):
        return "byte_array_nonempty" if value else "byte_array_empty"
    return "source_shape_unproven"


def strict_mapping(node):
    if not isinstance(node, yaml.MappingNode) or node.tag != "tag:yaml.org,2002:map":
        raise ValueError("mapping_shape")
    fields = {}
    for key, value in node.value:
        if not isinstance(key, yaml.ScalarNode) or key.tag != STRING_TAG or key.value in fields:
            raise ValueError("mapping_key")
        fields[key.value] = value
    return fields


def compare_field(source, fields, key):
    if source not in SOURCE_EMPTY:
        return "source_empty_unproven"
    if key not in fields:
        return "export_field_absent"
    node = fields[key]
    if not isinstance(node, yaml.ScalarNode) or node.tag != STRING_TAG or node.style is not None:
        return "export_scalar_unproven"
    if node.value != "":
        return "export_not_empty"
    return "empty_payload_equal"


def compare_heightmap(source, export):
    states = {key: source_state(source, key) for key in FIELDS}
    try:
        fields = strict_mapping(export)
    except (TypeError, ValueError):
        return {key: "export_parent_unproven" for key in FIELDS}
    return {key: compare_field(states[key], fields, key) for key in FIELDS}


def synthetic_node(text):
    """Synthetic fixture loader only; actual caller must use native trace parser."""
    if not isinstance(text, str) or len(text) > 4096:
        raise ValueError("fixture_budget")
    if any(isinstance(event, yaml.AliasEvent) for event in yaml.parse(text, Loader=yaml.BaseLoader)):
        raise ValueError("fixture_alias")
    return yaml.compose(text, Loader=yaml.BaseLoader)
