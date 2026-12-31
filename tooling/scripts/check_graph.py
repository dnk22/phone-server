"""Validate documentation graph identifiers, paths, relationships and skill headers."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
RELATIONS = {"requires", "uses_skill", "specifies", "implements", "contains", "integrates_with",
             "references", "evidenced_by", "supersedes"}


def validate(root, graph):
    errors = []
    ids = set()
    for node in graph["nodes"]:
        key, path = node["id"], node["path"]
        target = (root / path).resolve()
        if key in ids:
            errors.append(f"duplicate node: {key}")
        ids.add(key)
        if Path(path).is_absolute() or not target.is_relative_to(root.resolve()) or not target.exists():
            errors.append(f"invalid node path: {key} -> {path}")
        elif node["kind"] == "skill":
            header = target.read_text().split("---", 2)
            if len(header) != 3 or "name:" not in header[1] or "description:" not in header[1]:
                errors.append(f"missing skill metadata: {key}")
    reach = {graph["entrypoint"]}
    if not (reach | set(graph["default_read"])) <= ids:
        errors.append("unknown entrypoint/default_read")
    seen = set()
    for edge in graph["edges"]:
        triple = (edge["source"], edge["relation"], edge["target"])
        if triple in seen or not {triple[0], triple[2]} <= ids or triple[1] not in RELATIONS:
            errors.append(f"invalid/duplicate edge: {triple}")
        seen.add(triple)
    while True:
        next_reach = reach | {target for source, _, target in seen if source in reach}
        if reach == next_reach:
            break
        reach = next_reach
    if ids - reach:
        errors.append(f"unreachable nodes: {sorted(ids - reach)}")
    for route, entry in graph["routes"].items():
        for field in ("required", "conditional", "evidence", "source"):
            values = entry[field]
            if len(values) != len(set(values)) or not set(values) <= ids:
                errors.append(f"invalid node reference: {route}/{field}")
    return errors


def main():
    graph = json.loads((ROOT / "docs/graph.json").read_text())
    errors = validate(ROOT, graph)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Graph PASS: {len(graph['nodes'])} nodes, {len(graph['edges'])} edges, {len(graph['routes'])} routes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
