import contextlib, io, json, tempfile, unittest
from pathlib import Path
from rojo_check import check, main

class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); (self.root/'src').mkdir(); self.file = self.root/'default.project.json'
    def tree(self, tree):
        self.file.write_text(json.dumps({'tree':tree}), encoding='utf-8'); return check(self.file)
    def codes(self, tree): return [f['code'] for f in self.tree(tree)]
    def test_valid(self): self.assertEqual(self.codes({'A':{'$path':'src'}}),[])
    def test_missing(self): self.assertEqual(self.codes({'$path':'missing'}),['missing-path'])
    def test_optional_missing(self): self.assertEqual(self.codes({'$path':{'optional':'missing'}}),[])
    def test_optional_existing(self): self.assertEqual(self.codes({'$path':{'optional':'src'}}),[])
    def test_optional_bad(self): self.assertEqual(self.codes({'$path':{'optional':False}}),['invalid-path'])
    def test_duplicate(self): self.assertEqual(self.codes({'A':{'$path':'src'},'B':{'$path':'src'}}),['duplicate-path'])
    def test_outside(self): self.assertIn('outside-root',self.codes({'$path':'..'}))
    def test_invalid(self): self.assertEqual(self.codes({'$path':42}),['invalid-path'])
    def test_empty(self): self.assertEqual(self.codes({'$path':' '}),['invalid-path'])
    def test_nul(self): self.assertEqual(self.codes({'$path':'\x00'}),['invalid-path'])
    def test_bad_node(self): self.assertEqual(self.codes({'A':42}),['invalid-node'])
    def test_bad_class(self): self.assertEqual(self.codes({'$className':42}),['invalid-field'])
    def test_bad_properties(self): self.assertEqual(self.codes({'$properties':[]}),['invalid-field'])
    def test_bad_attributes(self): self.assertEqual(self.codes({'$attributes':[]}),['invalid-field'])
    def test_bad_ignore(self): self.assertEqual(self.codes({'$ignoreUnknownInstances':1}),['invalid-field'])
    def test_metadata(self): self.assertEqual(self.codes({'$properties':{'Name':'A'},'$future':42}),['unknown-metadata'])
    def test_missing_file(self): self.assertEqual(check(self.file)[0]['code'],'read-error')
    def test_bad_json(self):
        self.file.write_text('{'); self.assertEqual(check(self.file)[0]['code'],'read-error')
    def test_missing_tree(self):
        self.file.write_text('{}'); self.assertEqual(check(self.file)[0]['code'],'invalid-project')
    def test_duplicate_key(self):
        self.file.write_text('{"tree":{},"tree":{}}'); self.assertEqual(check(self.file)[0]['code'],'duplicate-key')
    def test_nonfinite(self):
        self.file.write_text('{"tree":{"$properties":{"x":NaN}}}'); self.assertEqual(check(self.file)[0]['code'],'read-error')
    def test_bom(self):
        self.file.write_text('{"tree":{}}',encoding='utf-8-sig'); self.assertEqual(check(self.file),[])
    def test_name(self):
        self.file.write_text('{"name":42,"tree":{}}'); self.assertEqual(check(self.file)[0]['code'],'invalid-name')
    def test_depth(self):
        t={}
        for _ in range(102): t={'A':t}
        self.assertIn('depth-limit',self.codes(t))
    def test_cli(self):
        self.tree({'$path':'missing'}); out=io.StringIO()
        with contextlib.redirect_stdout(out): status=main([str(self.file),'--json'])
        self.assertEqual(status,1); self.assertEqual(json.loads(out.getvalue())[0]['findings'][0]['code'],'missing-path')
    def test_strict(self):
        self.tree({'$path':'..'})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(self.file)]),0); self.assertEqual(main([str(self.file),'--strict']),1)
    def test_multi(self):
        self.tree({})
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(main([str(self.file),str(self.root/'missing')]),1)

    def test_required_object(self): self.assertEqual(self.codes({'$path':{'required':'src'}}),[])
    def test_required_missing(self): self.assertEqual(self.codes({'$path':{'required':'missing'}}),['missing-path'])
    def test_mixed_path(self): self.assertEqual(self.codes({'$path':{'required':'src','optional':'src'}}),['invalid-path'])
    def test_project_metadata(self):
        self.file.write_text(json.dumps({'tree':{},'servePort':65536,'servePlaceIds':[True],'serveAddress':'bad','future':1}))
        self.assertEqual([f['code'] for f in check(self.file)].count('invalid-field'),3)
        self.assertIn('unknown-project-field',[f['code'] for f in check(self.file)])
    def test_engine_missing(self):
        from rojo_check import engine_check
        self.assertEqual(engine_check(self.file,'nonexistent-rojo-test-binary')[0]['code'],'engine-unavailable')
    def test_engine_mock(self):
        from unittest.mock import patch
        from rojo_check import engine_check
        with patch('rojo_check.shutil.which',return_value='rojo'), patch('rojo_check.subprocess.run') as run:
            def fake(args,**kwargs):
                Path(args[-1]).write_text('mock build')
                return type('Result',(),{'returncode':0})()
            run.side_effect=fake
            self.assertEqual(engine_check(self.file),[])
    def test_engine_failure(self):
        from unittest.mock import patch
        from rojo_check import engine_check
        with patch('rojo_check.shutil.which',return_value='rojo'), patch('rojo_check.subprocess.run') as run:
            run.return_value.returncode=1; run.return_value.stderr='build failed'
            self.assertEqual(engine_check(self.file)[0]['code'],'engine-build-failed')
