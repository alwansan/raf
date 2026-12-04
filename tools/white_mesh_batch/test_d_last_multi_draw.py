import unittest
from tools.white_mesh_batch.d_last_multi_draw import history
class History(unittest.TestCase):
    def test_four_prior_draws_and_two_engine_redirects(self):
        history()
