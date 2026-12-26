"""Minimal reader for KiCad 'kicadsexpr' netlists (kicad-cli sch export netlist)."""
import re


def parse_sexpr(text):
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack, cur = [], []
    for t in tokens:
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            if t.startswith('"'):
                t = t[1:-1].replace('\\"', '"').replace("\\\\", "\\")
            cur.append(t)
    return cur[0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def val(node, key, default=None):
    f = find(node, key)
    return f[0][1] if f and len(f[0]) > 1 else default


def read(path):
    root = parse_sexpr(open(path, encoding="utf-8").read())
    comps = {}
    for c in find(find(root, "components")[0], "comp"):
        ref = val(c, "ref")
        fields = {}
        for fs in find(c, "fields"):
            for f in find(fs, "field"):
                name = val(f, "name")
                v = f[2] if len(f) > 2 and not isinstance(f[2], list) else ""
                fields[name] = v
        for p in find(c, "property"):
            fields[val(p, "name")] = val(p, "value", "")
        comps[ref] = dict(ref=ref, value=val(c, "value", ""), footprint=val(c, "footprint", ""), fields=fields)
    nets = {}
    for n in find(find(root, "nets")[0], "net"):
        name = val(n, "name")
        nodes = [(val(x, "ref"), val(x, "pin")) for x in find(n, "node")]
        nets[name] = nodes
    return comps, nets
