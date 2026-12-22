#!/usr/bin/env python3
"""Replace words inside the native text layers (ソーステキスト) of one sequence in a .prproj.

Usage:
  python3 replace_telop_text.py <in.prproj> <out.prproj> --seq <sequence name> \
      --rule 'old=>new' [--rule 'old=>new' ...] [--dry-run]

- Each rule is a plain substring replacement applied to every telop text (NFC-normalised).
  Rules are applied in the order given.
- Every text param that changes gets a new unique BinaryHash; shared payloads whose only
  holder was rewritten are re-homed into the next empty reference (see SKILL.md on BinaryHash).
- Prints every change as: track(0-based) start_frame old -> new. Check this list before using
  the output, then run validate_prproj.py and open it in Premiere.
- Text params with keyframes, and text that cannot be read, are reported and skipped.
- A telop with several character styles is handled style by style; a rule cannot span two styles.
Requires telop_blob.py in the same folder.
"""
import argparse, base64, gzip, re, sys, unicodedata, os
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from telop_blob import get_runs, set_run, fake_hash

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--seq', required=True)
ap.add_argument('--rule', action='append', required=True)
ap.add_argument('--fps', type=float, default=60.0)
ap.add_argument('--dry-run', action='store_true')
a = ap.parse_args()
RULES = []
for r in a.rule:
    if '=>' not in r: sys.exit('rule must be old=>new: ' + r)
    o, n = r.split('=>', 1); RULES.append((unicodedata.normalize('NFC', o), unicodedata.normalize('NFC', n)))
TICKS = 254016000000
FR = int(TICKS / a.fps)

raw = gzip.open(a.src).read().decode('utf-8')
root = ET.fromstring(raw)
byid = {e.get('ObjectID'): e for e in root if e.get('ObjectID')}
byuid = {e.get('ObjectUID'): e for e in root if e.get('ObjectUID')}
def ref(e):
    r = e.get('ObjectRef'); u = e.get('ObjectURef')
    return byid.get(r) if r else byuid.get(u) if u else e
hm = {m.group(1): base64.b64decode(m.group(2)) for m in re.finditer(
    r'<StartKeyframeValue Encoding="base64" BinaryHash="([^"]*)">([^<]+)</StartKeyframeValue>', raw)}
seqs = [q for q in root.findall('Sequence') if q.findtext('Name') == a.seq]
if not seqs: sys.exit('sequence not found: ' + a.seq)

def params(ti):
    seen, found, stack = set(), [], [ti]
    while stack:
        e = stack.pop()
        for r in e.iter():
            rid = r.get('ObjectRef')
            if rid and rid not in seen:
                seen.add(rid); t = byid.get(rid)
                if t is None or t.tag in ('VideoClip', 'SubClip', 'VideoMediaSource', 'MasterClip', 'Media', 'Sequence'): continue
                if t.tag == 'ArbVideoComponentParam' and t.findtext('Name') == 'ソーステキスト': found.append(t)
                stack.append(t)
    return found

edits = {}
for tg in seqs[0].findall('.//TrackGroups/TrackGroup/Second'):
    g = ref(tg)
    if g.tag != 'VideoTrackGroup': continue
    for tr in g.findall('.//Tracks/Track'):
        k = int(tr.get('Index'))
        for it in ref(tr).findall('.//ClipItems/TrackItems/TrackItem'):
            ti = ref(it); s = int(ti.findtext('.//TrackItem/Start') or 0) // FR
            for p in params(ti):
                b = hm.get(p.find('StartKeyframeValue').get('BinaryHash'))
                try: runs = [unicodedata.normalize('NFC', t) for t in get_runs(b)] if b else None
                except ValueError: runs = None
                if runs is None: print('SKIP unreadable', k, s); continue
                new = list(runs)
                for o, n in RULES: new = [t.replace(o, n) for t in new]
                if new == runs or p.get('ObjectID') in edits: continue
                tn, u = ''.join(runs), ''.join(new)
                kf = p.find('Keyframes')
                if kf is not None and (kf.text or '').strip():
                    print('SKIP keyframed', k, s, tn); continue
                for i, t in enumerate(new):
                    if t != runs[i]: b = set_run(b, i, t)
                edits[p.get('ObjectID')] = b
                print(k, s, repr(tn), '->', repr(u))
print('changes', len(edits))
if a.dry_run or not edits: sys.exit(0)

def repl(m):
    pid = m.group(1)
    if pid not in edits: return m.group(0)
    nb = edits[pid]
    blk, c = re.subn(r'<StartKeyframeValue Encoding="base64"[^>]*>[^<]*</StartKeyframeValue>|<StartKeyframeValue Encoding="base64"[^>]*/>',
                     '<StartKeyframeValue Encoding="base64" BinaryHash="%s">%s</StartKeyframeValue>' % (fake_hash(nb), base64.b64encode(nb).decode()), m.group(0))
    assert c == 1, pid
    return blk
out = re.sub(r'<ArbVideoComponentParam ObjectID="(\d+)" .*?</ArbVideoComponentParam>', repl, raw, flags=re.S)
for h, payload in hm.items():
    if re.search(r'BinaryHash="%s">[^<]+<' % re.escape(h), out): continue
    m = re.search(r'<StartKeyframeValue Encoding="base64" BinaryHash="%s"\s*/>|<StartKeyframeValue Encoding="base64" BinaryHash="%s"></StartKeyframeValue>' % (re.escape(h), re.escape(h)), out)
    if not m: continue
    out = out[:m.start()] + '<StartKeyframeValue Encoding="base64" BinaryHash="%s">%s</StartKeyframeValue>' % (h, base64.b64encode(payload).decode()) + out[m.end():]
    print('rehomed', h)
if os.path.exists(a.out): sys.exit('refusing to overwrite ' + a.out)
with gzip.open(a.out, 'wb') as f: f.write(out.encode('utf-8'))
print('written', a.out)
