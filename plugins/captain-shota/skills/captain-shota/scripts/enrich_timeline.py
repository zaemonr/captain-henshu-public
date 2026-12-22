"""Enrich extract_timeline.py JSON without interpreting undocumented units."""
import argparse, base64, collections, hashlib, json, re, statistics, struct
import xml.etree.ElementTree as ET
from pathlib import Path

def enrich(data):
    blobs = {}
    for row in data['rows']:
        root = ET.fromstring('<root>'+row.pop('effects_xml')+'</root>')
        texts, fonts, params, blob_ids = [], set(), [], []
        for node in root:
            if node.tag.endswith('Param'):
                p = {'object_id':node.get('ObjectID'),'type':node.tag}
                for key in ['Name','ParameterID','StartKeyframe','CurrentValue','IsTimeVarying','UnitsString','Keyframes','KeyframeList']:
                    child = node.find(key)
                    if child is not None:
                        p[key] = ET.tostring(child,encoding='unicode') if len(child) else child.text
                params.append(p)
            for v in node.findall('./StartKeyframeValue'):
                if v.get('Encoding') != 'base64' or not v.text: continue
                try: b = base64.b64decode(v.text)
                except ValueError: continue
                digest = hashlib.sha256(b).hexdigest()
                blobs[digest] = base64.b64encode(b).decode()
                blob_ids.append(digest)
                for match in re.findall(rb'[A-Za-z][A-Za-z0-9_-]{4,70}',b):
                    s=match.decode()
                    if re.search(r'(Pro|Std|SourceHan)',s): fonts.add(s)
                # FlatBuffer string candidates; heuristic, not a schema decoder.
                for i in range(len(b)-5):
                    n=struct.unpack_from('<I',b,i)[0]
                    if not 2 <= n <= 2000 or i+4+n >= len(b) or b[i+4+n] != 0: continue
                    try: s=b[i+4:i+4+n].decode('utf-8')
                    except UnicodeDecodeError: continue
                    if re.search(r'[\u3040-\u30ff\u3400-\u9fff]',s) and all(ord(c)>=32 or c in '\r\n\t' for c in s):
                        if s not in texts: texts.append(s)
        row.update(texts=texts,fonts=sorted(fonts),params=params,design_blob_ids=sorted(set(blob_ids)))
    text_rows=[r for r in data['rows'] if r['texts']]
    active_text=[r for r in text_rows if r.get('disabled')!='true']
    counts=collections.Counter(r['track'] for r in data['rows'])
    audio=[r for r in data['rows'] if r['track'] in ['A7','A8','A9','A10']]
    for r in audio:
        if not active_text: continue
        near=min(active_text,key=lambda x:abs(x['start']-r['start']))
        delta=near['start']-r['start']
        r['nearest_text']={'clip_id':near['id'],'text':near['texts'],'delta_seconds':delta} if abs(delta)<=0.5 else None
    a7=[r for r in audio if r['track']=='A7' and r.get('disabled')!='true']
    matched=sum(bool(r.get('nearest_text')) and abs(r['nearest_text']['delta_seconds'])<=1001/60000+1e-8 for r in a7)
    data['statistics']={'clips':len(data['rows']),'tracks':dict(counts),'text_candidate_clips':len(text_rows),'active_a7':len(a7),'a7_text_start_match_1_frame':matched,'text_duration_median_seconds':statistics.median(r['end']-r['start'] for r in text_rows),'audio_tracks':{t:{'clips':counts[t],'unique_names':len(set(r['name'] for r in audio if r['track']==t))} for t in ['A7','A8','A9','A10']}}
    data['design_blobs_base64']=blobs
    data['limitations']=['Main-sequence direct clips only; nests are not expanded.','Text candidates are heuristic UTF-8 extraction; English-only text may be omitted.','Raw parameter units are not calibrated against Premiere UI.','Design blobs are preserved, not fully decoded; do not edit binary structures blindly.','Audio has not been perceptually evaluated.','Matching duration and sampled captions does not prove every frame or audio sample is identical.']
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    data=enrich(json.loads(Path(a.input).read_text()))
    Path(a.output).write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print(json.dumps(data['statistics'],ensure_ascii=False))
