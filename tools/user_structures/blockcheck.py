#!/usr/bin/env python3
"""Check every block name / property / value of a structure .nbt against the vanilla block list (npm 'minecraft-data')."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbtio

def check(nbt_path, blocks_json):
    byname = {b['name']: b for b in json.load(open(blocks_json))}
    d = nbtio.plain(nbtio.load(nbt_path))
    bad = []
    for p in d['palette']:
        n = p['Name'][10:]
        if n not in byname: bad.append(('unknown block', n)); continue
        props = p.get('Properties', {})
        states = {s['name']: s for s in byname[n].get('states', [])}
        for k, v in props.items():
            if k not in states: bad.append(('unknown prop', n, k)); continue
            s = states[k]
            vals = s.get('values') or (['true', 'false'] if s['type'] == 'bool' else list(range(s['num_values'])))
            if str(v) not in [str(x) for x in vals]: bad.append(('bad value', n, k, v))
        for k in states:
            if k not in props: bad.append(('missing prop', n, k))
    return bad

if __name__ == "__main__":
    bad = check(sys.argv[1], sys.argv[2])
    print(sys.argv[1], "->", len(bad), "issues")
    for b in bad[:30]: print(" ", b)
