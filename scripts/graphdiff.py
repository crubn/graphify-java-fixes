import json, sys
def load(p):
    g = json.load(open(p))
    nodes = {n["id"]: (n.get("label"), n.get("source_file")) for n in g["nodes"]}
    links = g.get("links") or g.get("edges")
    edges = {(e["source"], e.get("relation"), e["target"]) for e in links}
    return nodes, edges
a, b = load(sys.argv[1]), load(sys.argv[2])
print(f"  nodes {len(a[0])}/{len(b[0])} edges {len(a[1])}/{len(b[1])}")
for k in sorted(set(a[0]) ^ set(b[0]))[:10]: print("   node only in", "A" if k in a[0] else "B", k)
for e in sorted(a[1] - b[1])[:10]: print("   edge only A", e)
for e in sorted(b[1] - a[1])[:10]: print("   edge only B", e)
