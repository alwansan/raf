"""Source-free conservative typed Private access-chain candidate analysis.

Only exact constant-index paths and same-block reaching stores. Component
candidates are NOT whole-value reload edges. No execution, alias generalization,
shader output equivalence, original source admission or runtime claims.
"""
import collections
import re
import unittest
from priority_sh_function_local_store import Index, BARRIERS

CHAINS = {"OpAccessChain", "OpInBoundsAccessChain"}
LIMIT = 4096
DEPTH = 8

class Unresolved(ValueError):
    pass

def need(condition, reason):
    if not condition:
        raise Unresolved(reason)

def definition(idx, value):
    need(value in idx.defs, "missing_definition")
    i = idx.defs[value]
    _, op, args = idx.records[i]
    return i, op, args

def pointer_type(idx, tid):
    i, op, args = definition(idx, tid)
    need(op == "OpTypePointer" and len(args) == 2 and args[0] == "Private"
         and idx.scope[i] == (None, None), "pointer_type")
    return args[1]

def decimal(token, upper):
    need(isinstance(token, str) and len(token) <= 10 and
         re.fullmatch(r"0|[1-9][0-9]*", token) is not None, "nonliteral_index")
    n = int(token)
    need(n <= upper, "index_range")
    return n

def constant_index(idx, value, before):
    i, op, args = definition(idx, value)
    need(i < before and idx.scope[i] == (None, None) and
         op == "OpConstant" and len(args) == 2, "nonconstant_index")
    ti, to, tv = definition(idx, args[0])
    need(ti < i and to == "OpTypeInt" and tv in (["32", "0"], ["32", "1"])
         and idx.value_types.get(value) == args[0], "index_type")
    return decimal(args[1], 2147483647 if tv[1] == "1" else 4294967295)

def element_type(idx, tid, n, before):
    i, op, a = definition(idx, tid)
    need(i < before and idx.scope[i] == (None, None), "type_scope")
    if op == "OpTypeStruct":
        need(0 < len(a) <= 256 and n < len(a), "struct_index")
        out = a[n]
    elif op in {"OpTypeVector", "OpTypeMatrix"}:
        need(len(a) == 2, "composite_type")
        count = decimal(a[1], 4)
        need(2 <= count and n < count, "vector_matrix_index")
        out = a[0]
        _, child, child_args = definition(idx, out)
        need((op == "OpTypeVector" and child in {"OpTypeFloat", "OpTypeInt", "OpTypeBool"})
             or (op == "OpTypeMatrix" and child == "OpTypeVector" and len(child_args) == 2),
             "composite_element_type")
    elif op == "OpTypeArray":
        need(len(a) == 2, "array_type")
        count = constant_index(idx, a[1], i)
        need(0 < count <= LIMIT and n < count, "array_index")
        out = a[0]
    else:
        raise Unresolved("unsupported_composite")
    oi, oo, _ = definition(idx, out)
    need(oi < i and oo.startswith("OpType") and oo != "OpTypePointer", "child_type")
    return out

def relation(a, b):
    """Path relation for two already authenticated paths under the same root."""
    if a == b:
        return "same"
    if a == b[:len(a)]:
        return "ancestor"
    if b == a[:len(b)]:
        return "descendant"
    return "disjoint"

def root_closure(idx, root):
    ri, op, a = definition(idx, root)
    need(op == "OpVariable" and len(a) in (2, 3) and a[1] == "Private"
         and idx.scope[ri] == (None, None), "private_root")
    typ = pointer_type(idx, a[0])
    need(idx.value_types.get(root) == a[0], "root_type")
    if len(a) == 3:
        ii, io, _ = definition(idx, a[2])
        need(ii < ri and idx.scope[ii] == (None, None) and
             io in {"OpConstant", "OpConstantComposite", "OpConstantNull", "OpUndef"}
             and idx.value_types.get(a[2]) == typ, "initializer")
    paths = {root: ((), typ)}
    pending = [root]
    accesses = []
    count = 0
    while pending:
        p = pending.pop()
        path, t = paths[p]
        pi = idx.defs[p]
        for j in idx.uses[p]:
            count += 1
            need(count <= LIMIT and j > pi, "use_bound_or_order")
            d, op, a = idx.records[j]
            fn, block = idx.scope[j]
            need(fn is not None and block is not None, "use_scope")
            if p != root:
                need(idx.scope[pi] == (fn, block), "cross_block_pointer")
            if op in CHAINS and d is not None and len(a) >= 3 and a[1] == p:
                need(d not in paths and p not in a[2:] and
                     len(path) + len(a[2:]) <= DEPTH, "chain_bound")
                q = path
                result_t = t
                for v in a[2:]:
                    n = constant_index(idx, v, j)
                    result_t = element_type(idx, result_t, n, j)
                    q += (n,)
                need(pointer_type(idx, a[0]) == result_t and
                     idx.value_types.get(d) == a[0], "chain_result_type")
                paths[d] = (q, result_t)
                pending.append(d)
            elif op == "OpLoad" and d is not None and a == [t, p]:
                need(idx.value_types.get(d) == t, "load_type")
                accesses.append((j, "load", path, d))
            elif op == "OpStore" and d is None and len(a) == 2 and a[0] == p and a[1] != p:
                vi, _, _ = definition(idx, a[1])
                need(vi < j and idx.value_types.get(a[1]) == t, "store_type")
                accesses.append((j, "store", path, a[1]))
            else:
                raise Unresolved("pointer_escape_or_other_use")
    need(len({j for j, *_ in accesses}) == len(accesses), "duplicate_access")
    return paths, sorted(accesses)

def candidates(idx, root, store_index):
    """Return exact whole-value/component candidates and unresolved categories.

    No candidates from an escaped root, any other function, or unknown chain.
    The relative component path must be propagated by a separate typed analysis.
    """
    try:
        paths, accesses = root_closure(idx, root)
        matches = [a for a in accesses if a[0] == store_index and a[1] == "store"]
        need(len(matches) == 1, "store_identity")
        _, _, stored, _ = matches[0]
        fn, block = idx.scope[store_index]
        need(all(idx.scope[j][0] == fn for j, *_ in accesses), "cross_function")
    except Unresolved as e:
        return {"status": str(e), "exact": (), "components": (), "rejected": ()}
    exact, components, rejected = [], [], []
    writes = []
    for j, op, path, value in accesses:
        if j <= store_index:
            continue
        if idx.scope[j] != (fn, block):
            if op == "load":
                rejected.append((value, "cross_block"))
            continue
        if op == "store":
            writes.append(path)
            continue
        r = relation(stored, path)
        if r == "disjoint":
            rejected.append((value, "disjoint"))
        elif r == "descendant":
            rejected.append((value, "ancestor_load_unproved"))
        elif any(relation(w, path) != "disjoint" for w in writes):
            rejected.append((value, "overlapping_write"))
        elif any(idx.records[k][1] in BARRIERS or idx.records[k][1].startswith("OpAtomic")
                 for k in range(store_index + 1, j)):
            rejected.append((value, "barrier"))
        elif r == "same":
            exact.append(value)
        else:
            components.append((value, path[len(stored):]))
    return {"status": "classified", "exact": tuple(exact),
            "components": tuple(components), "rejected": tuple(rejected)}

HEADER = """%f = OpTypeFloat 32
%i = OpTypeInt 32 1
%zero = OpConstant %i 0
%one = OpConstant %i 1
%two = OpConstant %i 2
%negative = OpConstant %i -1
%v = OpTypeVector %f 2
%a = OpTypeArray %v %two
%s = OpTypeStruct %v %a
%pf = OpTypePointer Private %f
%pv = OpTypePointer Private %v
%pa = OpTypePointer Private %a
%ps = OpTypePointer Private %s
%x = OpConstant %f 1
%y = OpConstant %f 2
%vec = OpConstantComposite %v %x %y
%arr = OpConstantComposite %a %vec %vec
%struct = OpConstantComposite %s %vec %arr
%root = OpVariable %ps Private
%fn = OpFunction %f None %ft
%b = OpLabel
"""
def fixture(body):
    records = []
    types = {}
    for line in (HEADER + body + "\nOpReturn\nOpFunctionEnd\n").splitlines():
        tok = line.split()
        if not tok:
            continue
        if len(tok) >= 3 and tok[1] == "=":
            d, op, a = tok[0], tok[2], tok[3:]
            if op in CHAINS or op in {"OpConstant", "OpConstantComposite", "OpVariable",
                                     "OpLoad", "OpCopyObject", "OpSpecConstant", "OpUndef"}:
                types[d] = a[0]
        else:
            d, op, a = None, tok[0], tok[1:]
        records.append((d, op, a))
    idx = Index(records, types)
    stores = [j for j, (_, op, _) in enumerate(records) if op == "OpStore"]
    return candidates(idx, "%root", stores[0])

WHOLE = "OpStore %root %struct\n"
VEC = "%p = OpAccessChain %pv %root %zero\n"
X = "%px = OpAccessChain %pf %p %zero\n"
Y = "%py = OpInBoundsAccessChain %pf %p %one\n"
LX = "%lx = OpLoad %f %px\n"
LY = "%ly = OpLoad %f %py\n"

class Controls(unittest.TestCase):
    def test_whole(self):
        self.assertEqual(fixture(WHOLE + "%l = OpLoad %s %root\n")["exact"], ("%l",))
    def test_component_not_whole(self):
        q = fixture(WHOLE + VEC + X + LX)
        self.assertEqual((q["exact"], q["components"]), ((), (("%lx", (0, 0)),)))
    def test_nested_array(self):
        q = fixture(WHOLE + "%p = OpAccessChain %pf %root %one %one %zero\n%l = OpLoad %f %p\n")
        self.assertEqual(q["components"], (("%l", (1, 1, 0)),))
    def test_equivalent_chain(self):
        q = fixture(VEC + X + "OpStore %px %x\n%p2 = OpAccessChain %pf %root %zero %zero\n%l = OpLoad %f %p2\n")
        self.assertEqual(q["exact"], ("%l",))
    def test_disjoint_write(self):
        q = fixture(WHOLE + VEC + X + Y + "OpStore %py %y\n" + LX)
        self.assertEqual(q["components"], (("%lx", (0, 0)),))
    def test_overlapping_write(self):
        q = fixture(WHOLE + VEC + X + "OpStore %px %x\n" + LX)
        self.assertEqual(q["rejected"], (("%lx", "overlapping_write"),))
    def test_ancestor_write(self):
        q = fixture(WHOLE + VEC + X + "OpStore %p %vec\n" + LX)
        self.assertEqual(q["rejected"], (("%lx", "overlapping_write"),))
    def test_descendant_write_blocks_whole(self):
        q = fixture(WHOLE + VEC + X + "OpStore %px %x\n%l = OpLoad %s %root\n")
        self.assertEqual(q["rejected"], (("%l", "overlapping_write"),))
    def test_ancestor_read(self):
        q = fixture(VEC + X + "OpStore %px %x\n%l = OpLoad %s %root\n")
        self.assertEqual(q["rejected"], (("%l", "ancestor_load_unproved"),))
    def test_disjoint_read(self):
        q = fixture(VEC + X + Y + "OpStore %px %x\n" + LY)
        self.assertEqual(q["rejected"], (("%ly", "disjoint"),))
    def test_negative(self):
        self.assertEqual(fixture(WHOLE + "%p = OpAccessChain %pv %root %negative\n")["status"], "nonliteral_index")
    def test_out_of_range(self):
        self.assertEqual(fixture(WHOLE + "%p = OpAccessChain %pv %root %two\n")["status"], "struct_index")
    def test_wrong_result_type(self):
        self.assertEqual(fixture(WHOLE + "%p = OpAccessChain %pf %root %zero\n")["status"], "chain_result_type")
    def test_dynamic_index(self):
        self.assertEqual(fixture(WHOLE + "%d = OpUndef %i\n%p = OpAccessChain %pv %root %d\n")["status"], "nonconstant_index")
    def test_pointer_copy(self):
        self.assertEqual(fixture(WHOLE + VEC + "%copy = OpCopyObject %pv %p\n")["status"], "pointer_escape_or_other_use")
    def test_ptr_access_chain(self):
        self.assertEqual(fixture(WHOLE + "%p = OpPtrAccessChain %pv %root %zero\n")["status"], "pointer_escape_or_other_use")
    def test_memory_operand(self):
        self.assertEqual(fixture(WHOLE + "%l = OpLoad %s %root Volatile\n")["status"], "pointer_escape_or_other_use")
    def test_barrier(self):
        q = fixture(WHOLE + VEC + X + "OpMemoryBarrier %zero %one\n" + LX)
        self.assertEqual(q["rejected"], (("%lx", "barrier"),))
    def test_cross_block(self):
        q = fixture(WHOLE + "OpBranch %b2\n%b2 = OpLabel\n%l = OpLoad %s %root\n")
        self.assertEqual(q["rejected"], (("%l", "cross_block"),))
    def test_cross_block_pointer(self):
        self.assertEqual(fixture(WHOLE + VEC + "OpBranch %b2\n%b2 = OpLabel\n%l = OpLoad %v %p\n")["status"], "cross_block_pointer")
    def test_wrong_store_type(self):
        self.assertEqual(fixture("OpStore %root %x\n")["status"], "store_type")
    def test_no_read(self):
        q = fixture(WHOLE + VEC + X)
        self.assertEqual((q["status"], q["components"], q["exact"]), ("classified", (), ()))
    def test_before_overwrite(self):
        q = fixture(WHOLE + VEC + X + LX + "OpStore %px %x\n%l2 = OpLoad %f %px\n")
        self.assertEqual((q["components"], q["rejected"]), ((("%lx", (0, 0)),), (("%l2", "overlapping_write"),)))
    def test_unknown_use_blocks_valid_read(self):
        q = fixture(WHOLE + VEC + X + LX + "%copy = OpCopyObject %pf %px\n")
        self.assertEqual((q["status"], q["components"]), ("pointer_escape_or_other_use", ()))

if __name__ == "__main__":
    r = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    if r.wasSuccessful():
        print("GT_SH_PRIVATE_ACCESS_CHAIN_FIXTURE_PASS=" + str(r.testsRun))
    raise SystemExit(0 if r.wasSuccessful() else 2)
