"""python -m unittest discover -s scripts"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compare  # noqa: E402
import measure  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name).resolve() / "proj"
        self.r.mkdir()

    def write(self, **files):
        for name, text in files.items():
            p = self.r / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")

    def mods(self, **opts):
        r = measure.measure(self.r, **opts)
        return r, {m["id"]: m for m in r["modules"]}

    def cli(self, *args, mod=measure):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            c = mod.main([str(x) for x in args])
        return c, o.getvalue(), e.getvalue()


class Python(Base):
    def test_metrics_and_cycle(self):
        self.write(**{"shop/__init__.py": "", "shop/db.py": "class Db: pass",
                      "shop/a.py": "from shop.db import Db\nfrom . import b", "shop/b.py": "from shop import db\nimport shop.a",
                      "shop/port.py": "from typing import Protocol\nclass P(Protocol): ...\nclass Q(Protocol[int]): ..."})
        r, m = self.mods()
        self.assertEqual((m["shop/db.py"]["ca"], m["shop/db.py"]["ce"], m["shop/db.py"]["d"]), (2, 0, 1.0))
        self.assertEqual(m["shop/port.py"]["a"], 1.0)
        self.assertEqual([c["modules"] for c in r["cycles"]], [["shop/a.py", "shop/b.py"]])
        self.assertEqual(r["cycles"][0]["example"], ["shop/a.py", "shop/b.py", "shop/a.py"])

    def test_folder_is_its_own_package(self):
        self.write(**{"__init__.py": "", "x.py": "from proj.y import z", "y.py": "z = 1"})
        self.assertEqual(self.mods()[1]["y.py"]["ca"], 1)

    def test_src_layout_and_services_with_same_name(self):
        self.write(**{"src/pk/__init__.py": "", "src/pk/a.py": "from pk.b import x", "src/pk/b.py": "x=1",
                      "s1/util.py": "", "s1/m.py": "import util", "s2/util.py": "", "s2/m.py": "import util"})
        _, m = self.mods()
        self.assertEqual(m["src/pk/b.py"]["ca"], 1)
        self.assertEqual(m["s1/m.py"]["depends_on"], ["s1/util.py"])
        self.assertEqual(m["s2/m.py"]["depends_on"], ["s2/util.py"])

    def test_standard_library_is_not_a_dependency(self):
        self.write(**{"app/logging.py": "", "main.py": "import logging\nimport os.path"})
        self.assertEqual(self.mods()[1]["app/logging.py"]["ca"], 0)

    def test_invalid_syntax_and_tests_are_ignored(self):
        self.write(**{"a.py": "import b", "b.py": "def (", "test_a.py": "import a"})
        r, m = self.mods()
        self.assertEqual({i["file"] for i in r["ignored"]}, {"b.py", "test_a.py"})
        self.assertEqual(m["a.py"]["ca"], 0)
        self.assertEqual(self.mods(with_tests=True)[1]["a.py"]["ca"], 1)

    def test_type_checking_does_not_create_cycle(self):
        self.write(**{"a.py": "import typing as t\nif t.TYPE_CHECKING:\n    from b import B\nelse:\n    import c",
                      "b.py": "import a", "c.py": "import a"})
        r, m = self.mods()
        self.assertEqual([c["modules"] for c in r["cycles"]], [["a.py", "c.py"]])
        self.assertEqual(m["b.py"]["ca"], 1)


class TypeScript(Base):
    def test_import_forms(self):
        self.write(**{"tsconfig.json": '{ // c\n "compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"],}}}',
                      "src/a.ts": 'import {\n  B,\n} from "./b.js";\nimport type { P } from "@/port";\nexport * from \'./d\';\n// import "./e"\nconst u = "http://x"; import("./f")',
                      "src/b.ts": "export class B {}", "src/port.ts": "export interface P {}\nexport abstract class Q {}",
                      "src/d/index.ts": "import './../g'", "src/e.ts": "", "src/f.tsx": "", "src/g.js": "const a = require('./b')"})
        r, m = self.mods(language="ts")
        self.assertEqual(m["src/a.ts"]["depends_on"], ["src/b.ts", "src/d/index.ts", "src/f.tsx", "src/port.ts"])
        self.assertEqual(m["src/e.ts"]["ca"], 0)
        self.assertEqual((m["src/port.ts"]["a"], m["src/b.ts"]["a"], m["src/b.ts"]["ca"]), (1.0, 0.0, 2))
        self.assertEqual(m["src/d/index.ts"]["depends_on"], ["src/g.js"])

    def test_monorepo_and_lost_import(self):
        self.write(**{"packages/core/package.json": '{"name":"@x/core"}', "packages/core/src/index.ts": "",
                      "apps/web/a.ts": "import n from '@x/core'\nimport './gone'\nimport './a.css'"})
        r, m = self.mods()
        self.assertEqual(m["packages/core/src/index.ts"]["ca"], 1)
        self.assertTrue(any("1 relative imports" in w for w in r["warnings"]))

    def test_type_import_does_not_create_cycle(self):
        self.write(**{"a.ts": "import type { B } from './b'", "b.ts": "import { a } from './a'"})
        r, m = self.mods()
        self.assertEqual((r["cycles"], m["b.ts"]["ca"]), ([], 1))
        self.assertTrue(any("only for types" in x for x in r["warnings"]))

    def test_build_inside_src_is_code(self):
        self.write(**{"package.json": "{}", "dist/x.js": "", "src/build/y.ts": "", "src/z.ts": "import type from './build/y'"})
        r, m = self.mods()
        self.assertEqual(set(m), {"src/build/y.ts", "src/z.ts"})
        self.assertEqual(m["src/build/y.ts"]["ca"], 1)

    def test_group_by_folder(self):
        self.write(**{"a/x.ts": "import '../b/y'", "a/z.ts": "import './x'", "b/y.ts": ""})
        r, m = self.mods(group="folder")
        self.assertEqual((m["a"]["ce"], m["b"]["ca"], m["a"]["files"]), (1, 1, 2))


class CommandLine(Base):
    def test_errors(self):
        self.assertEqual(self.cli(self.r / "nothing")[0], 2)
        self.assertEqual(self.cli(self.r)[0], 2)
        self.write(**{"main.go": "package main"})
        c, o, e = self.cli(self.r)
        self.assertEqual((c, o), (2, ""))
        self.assertIn("no Python", e)

    def test_left_out(self):
        self.write(**{f"m{i}.py": "" for i in range(12)})
        self.assertIn("2 modules left out", self.cli(self.r)[1])

    def test_ref_and_changes(self):
        def g(*a):
            subprocess.run(["git", "-C", str(self.r), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
        self.write(**{"a.py": "import b", "b.py": ""})
        g("init", "-q"), g("add", "."), g("commit", "-qm", "1")
        self.write(**{"b.py": "import a"})
        old, new = self.r.parent / "o.json", self.r.parent / "n.json"
        self.assertEqual(self.cli(self.r, "--ref", "HEAD", "--output", old)[0], 0)
        c, o, _ = self.cli(self.r, "--changes", 30, "--output", new)
        self.assertEqual(c, 0)
        self.assertEqual({m["changes"] for m in json.loads(new.read_text("utf-8"))["modules"]}, {1})
        c, o, _ = self.cli(old, new, "--fail-if", "new-cycle", mod=compare)
        self.assertEqual((c, json.loads(o)["new_cycles"]), (1, [["a.py", "b.py"]]))
        self.assertEqual(self.cli(self.r, "--ref", "does-not-exist")[0], 2)
        self.assertEqual((self.r / "b.py").read_text(), "import a")

    def test_compare_rejects_different_measurements(self):
        self.write(**{"a.py": ""})
        x, y = self.r.parent / "x.json", self.r.parent / "y.json"
        self.cli(self.r, "--output", x), self.cli(self.r, "--group", "folder", "--output", y)
        self.assertEqual(self.cli(x, y, mod=compare)[0], 2)


if __name__ == "__main__":
    unittest.main()
