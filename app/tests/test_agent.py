import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from ail_agent import build, generate
from studio import dependencies, folder


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((Path(__file__).resolve().parents[2]/'examples'/'agent-plan.json').read_text(encoding='utf8'))

    def test_generate(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/'projects'
            preview = generate(self.plan, root=root)
            self.assertFalse(root.exists())
            p = Path(generate(self.plan, True, root)['canvas'])
            d = json.loads(p.read_text(encoding='utf8'))
            self.assertEqual(preview['dependencies'], dependencies(d))
            self.assertTrue(list((folder(p)/'開發/前端').glob('*.md')))
            with self.assertRaises(FileExistsError):
                generate(self.plan, True, root)

    def test_invalid(self):
        for name in ['..', 'x/y', 'C:', 'CON']:
            with self.assertRaises(ValueError):
                build(dict(self.plan, project=name))
        for wait in ['missing', '整合驗收']:
            self.plan['nodes'][0]['after'] = [wait]
            with self.assertRaises(ValueError):
                build(self.plan)
