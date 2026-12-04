import unittest
from types import SimpleNamespace as N
from scripts.gt_original_script_error_owner import owner_index,token_context,summarize_sites,family_clues

def td(ns,name,fields=(),methods=()):
    return N(TypeNamespace=ns,TypeName=name,FieldList=[N(row=N(Name=x)) for x in fields],MethodList=[N(row=x) for x in methods])

class Controls(unittest.TestCase):
    def test_exact_owner_and_nested_family(self):
        a=td("Example","Root"); b=td("","Nested"); c=td("","NestedChild")
        paths=owner_index("Target",[a,b,c],[(b,a),(c,b)])
        self.assertEqual(list(paths),["Assets/Scripts/Target/Example/Root.cs"])
        self.assertEqual(paths["Assets/Scripts/Target/Example/Root.cs"],[[a,b,c]])
    def test_duplicate_path_and_no_generic_guess(self):
        a=td("Example","Root"); b=td("Example","Root"); c=td("Example","Generic"+chr(96)+"1")
        paths=owner_index("Target",[a,b,c],[])
        self.assertEqual(len(paths["Assets/Scripts/Target/Example/Root.cs"]),2)
        self.assertNotIn("Assets/Scripts/Target/Example/Generic.cs",paths)
    def test_reject_invalid_nested_metadata(self):
        a=td("","A");b=td("","B")
        with self.assertRaises(ValueError):owner_index("Target",[a,b],[(a,b),(b,a)])
        with self.assertRaises(ValueError):owner_index("Target",[a,b],[(b,a),(b,a)])
    def test_lexical_context(self):
        cases=[("using Missing;",7,0),("[Missing]",2,1),("A.Missing;",3,2),
               ("new Missing()",5,3),("List<Missing>",6,4),("Missing value;",1,5),
               ("\U0001f600 Missing;",4,5)]
        for line,col,expected in cases:self.assertEqual(token_context(line,col,"Missing"),expected)
        with self.assertRaises(ValueError):token_context("MissingOther",1,"Missing")
        with self.assertRaises(ValueError):token_context("preMissing",4,"Missing")
    def test_site_partition_and_nonexclusive_clues(self):
        sites=[("A","Missing",5),("A","Missing",4),("B","Missing",0),("C","Unknown",3)]
        r=summarize_sites(sites,{"A":[["owner"]],"B":[["one"],["two"]]},lambda family:({"Missing"},{"Missing"},{"Other"},{"Missing"}))
        self.assertEqual(r["cs0246_owner_distinct_files"],3)
        self.assertEqual(r["cs0246_owner_file_categories"],[1,1,1])
        self.assertEqual(r["cs0246_owner_site_categories"],[1,1,2])
        self.assertEqual(r["cs0246_owner_token_context_categories"],[1,0,0,1,1,1])
        self.assertEqual(r["cs0246_owner_name_clue_counts"],[2,2,0,2])
        self.assertNotIn("Missing",str(r))
    def test_family_metadata_scope(self):
        m=N(Name="Method"); outsider=N(Name="OtherMethod")
        a=td("Example","A",["Field"],[m]); b=td("Example","B",["Outside"],[outsider])
        t=N(GenericParam=N(rows=[N(Name="T",Owner=N(row=a)),N(Name="M",Owner=N(row=m)),N(Name="U",Owner=N(row=b))]),
            PropertyMap=N(rows=[N(Parent=N(row=a),PropertyList=[N(row=N(Name="Property"))]),N(Parent=N(row=b),PropertyList=[N(row=N(Name="OtherProperty"))])]),
            EventMap=N(rows=[N(Parent=N(row=a),EventList=[N(row=N(Name="Event"))])]),
            MemberRef=N(rows=[N(Name="Reference")]))
        self.assertEqual(family_clues(t,[a]),({"T","M"},{"T","M","U"},{"Field","Method","Property","Event"},{"Reference"}))

if __name__=="__main__":unittest.main()
