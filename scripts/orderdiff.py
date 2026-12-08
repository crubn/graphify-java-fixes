"""Differential determinism check for graphify AST extraction.

Extracts the same corpus three times (sorted, reversed, shuffled file order)
and prints every node/edge that differs. CONTRIBUTING.md: extraction "must not
depend on filesystem ordering". Run from inside a graphify checkout:

    uv run python ../graphify-java-fixes/scripts/orderdiff.py <corpus_dir> .java,.kt <scratch_cache_dir>
"""
import random
import shutil
import sys
from pathlib import Path

from graphify.extract import extract


def run(root, files, cache, tag):
    c = Path(cache) / tag
    shutil.rmtree(c, ignore_errors=True)
    r = extract(files, cache_root=c, root=root)
    nodes = {n["id"]: (n.get("label"), n.get("source_file")) for n in r["nodes"]}
    edges = {(e["source"], e["relation"], e["target"], e.get("confidence")) for e in r["edges"]}
    return nodes, edges


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    exts = set(sys.argv[2].split(","))
    cache = sys.argv[3]
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in exts
                   and "graphify-out" not in p.parts)
    base = run(root, files, cache, "fwd")
    shuffled = files[:]
    random.Random(1).shuffle(shuffled)
    for name, order in (("rev", files[::-1]), ("shuf", shuffled)):
        other = run(root, order, cache, name)
        print(f"== fwd vs {name}: nodes {len(base[0])}/{len(other[0])} "
              f"edges {len(base[1])}/{len(other[1])}")
        for k in sorted(set(base[0]) ^ set(other[0]))[:20]:
            print("  node only in", "fwd" if k in base[0] else name, k)
        for e in sorted(base[1] - other[1])[:20]:
            print("  edge only fwd ", e)
        for e in sorted(other[1] - base[1])[:20]:
            print("  edge only", name, e)
