import copy
import json
import unittest

from check_graph import ROOT, validate


class GraphValidation(unittest.TestCase):
    def test_negative_cases(self):
        graph = json.loads((ROOT / "docs/graph.json").read_text())
        self.assertEqual(validate(ROOT, graph), [])
        changes = {
            "duplicate": lambda g: g["nodes"].append(g["nodes"][0]),
            "path": lambda g: g["nodes"][0].update(path="../outside"),
            "edge": lambda g: g["edges"][0].update(target="missing"),
            "route": lambda g: next(iter(g["routes"].values()))["required"].append("missing"),
            "unreachable": lambda g: g["nodes"].append(dict(id="orphan", path="AGENTS.md", kind="reference")),
        }
        for key, change in changes.items():
            with self.subTest(key=key):
                candidate = copy.deepcopy(graph)
                change(candidate)
                self.assertTrue(validate(ROOT, candidate))
