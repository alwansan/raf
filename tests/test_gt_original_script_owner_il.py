import unittest
from scripts.gt_original_script_error_owner import empty_il,validate_il

class Controls(unittest.TestCase):
    def row(self):
        row=empty_il()
        row.update(types=1,methods=2,bodies=1,no_body_methods=1,instructions=3)
        row["il_operand_categories"]=[1,0,0,0,0,2]
        row["type_reference_occurrences"][8]=1
        row["exact_name_occurrences"][8]=1
        return row
    def test_valid(self):
        self.assertEqual(validate_il(self.row(),1)["instructions"],3)
    def test_private_extra(self):
        row=self.row();row["unexpected"]="synthetic identifier"
        with self.assertRaises(ValueError):validate_il(row,1)
    def test_bad_operands(self):
        row=self.row();row["il_operand_categories"][0]=0
        with self.assertRaises(ValueError):validate_il(row,1)
    def test_bad_matches(self):
        row=self.row();row["arity_name_occurrences"][8]=1
        with self.assertRaises(ValueError):validate_il(row,1)
    def test_bad_identity(self):
        with self.assertRaises(ValueError):validate_il(self.row(),2)
    def test_bad_body_partition(self):
        row=self.row();row["bodies"]=2
        with self.assertRaises(ValueError):validate_il(row,1)

if __name__=="__main__":unittest.main()
