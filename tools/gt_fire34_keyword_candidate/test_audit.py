import unittest
from tools.gt_fire34_program_routes.audit import pair_stage_routes
from tools.gt_fire34_keyword_candidate.audit import switch_contract,routed_body,compare_routes
def program(*keys):
    return {"m_PlayerSubPrograms":[[{"m_KeywordIndices":list(k),"m_ShaderHardwareTier":0} for k in keys]]}
class CandidateTest(unittest.TestCase):
    def test_switch_exact_not_list_order(self):
        groups,common,_,_=pair_stage_routes(program((),(1,)),program((1,),()))
        name,routes=switch_contract({"m_KeywordNames":["AUTH_OTHER","AUTH_SWITCH"],"m_KeywordFlags":[0,0]},groups,common)
        self.assertEqual(name,"AUTH_SWITCH")
        self.assertEqual(groups[0][routes[True]][2]["m_KeywordIndices"],[1])
        self.assertEqual(groups[1][routes[False]][2]["m_KeywordIndices"],[])
    def test_scope_tier_and_reserved_name_fail_closed(self):
        for change in ({"m_LocalKeywordIndices":[1]},{"m_ShaderHardwareTier":2}):
            groups,common,_,_=pair_stage_routes(program((),(1,)),program((1,),()))
            groups[0][common[0]][2].update(change)
            with self.assertRaises(ValueError):
                switch_contract({"m_KeywordNames":["AUTH_OTHER","AUTH_SWITCH"],"m_KeywordFlags":[0,0]},groups,common)
        groups,common,_,_=pair_stage_routes(program((),(1,)),program((),(1,)))
        with self.assertRaisesRegex(ValueError,"^keyword_registry$"):
            switch_contract({"m_KeywordNames":["AUTH_OTHER","SHADER_STAGE_VERTEX"],"m_KeywordFlags":[0,0]},groups,common)
    def test_routed_body_two_exact_branches(self):
        self.assertEqual(routed_body("AUTH_SWITCH",{False:"OFF",True:"ON"}),
                         "#if defined(AUTH_SWITCH)\nON\n#else\nOFF\n#endif\n")
        with self.assertRaises(ValueError):routed_body("AUTH_SWITCH",{False:"OFF"})
    def test_binary_comparison_never_substitutes_wrong_route(self):
        bodies={False:"OFF",True:"ON"};body=routed_body("AUTH_SWITCH",bodies)
        def good(source,stage,keyword,enabled,root):
            return (bodies[enabled] if source==body else source).encode()+bytes([stage])
        self.assertEqual(compare_routes(bodies,body,"AUTH_SWITCH",None,compiler=good),4)
        def bad(source,stage,keyword,enabled,root):
            return (bodies[False] if source==body else source).encode()+bytes([stage])
        self.assertEqual(compare_routes(bodies,body,"AUTH_SWITCH",None,compiler=bad),2)
