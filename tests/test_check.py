import tempfile, unittest, json
from pathlib import Path
from rojo_check import check
class Checks(unittest.TestCase):
    def run_tree(self,tree):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'src').mkdir(); f=p/'default.project.json'; f.write_text(json.dumps({'tree':tree})); return [x['code'] for x in check(f)]
    def test_valid(self): self.assertEqual(self.run_tree({'A':{'$path':'src'}}),[])
    def test_missing(self): self.assertEqual(self.run_tree({'A':{'$path':'missing'}}),['missing-path'])
    def test_duplicate(self): self.assertEqual(self.run_tree({'A':{'$path':'src'},'B':{'$path':'src'}}),['duplicate-path'])
    def test_outside(self): self.assertEqual(self.run_tree({'A':{'$path':'../src'}}),['outside-root'])
    def test_invalid(self): self.assertEqual(self.run_tree({'A':{'$path':42}}),['invalid-path'])
    def test_bad_node(self): self.assertEqual(self.run_tree({'A':42}),['invalid-node'])
