"""Read-only structural audit. Nested times are local, never flattened."""
import argparse, collections, functools, gzip, hashlib, json, os
import xml.etree.ElementTree as E
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('evidence');p.add_argument('output');a=p.parse_args()
evidence=json.loads(Path(a.evidence).read_text());raw=Path(evidence['source']).read_bytes()
assert hashlib.sha256(raw).hexdigest()==evidence['source_sha256'], 'Project changed; refresh baseline first'
root=E.fromstring(gzip.decompress(raw));objects={x.get('ObjectID') or x.get('ObjectUID'):x for x in root if x.get('ObjectID') or x.get('ObjectUID')};T=254016000000
def ref(e):return objects.get(e.get('ObjectRef') or e.get('ObjectURef')) if e is not None else None
def graph(node,seen=None):
    if node is None:return []
    seen=set() if seen is None else seen;k=node.get('ObjectID') or node.get('ObjectUID')
    if k in seen:return []
    if k:seen.add(k)
    result=[node]
    for child in node.iter():
        if child is node or child.tag in ['Sequence','MasterClip','Markers']:continue
        target=ref(child)
        if target is not None:result.extend(graph(target,seen))
    return result
@functools.lru_cache(None)
def source_info(key):
    nodes=graph(objects.get(key));paths=set();nested=set()
    for n in nodes:
        paths.update(x.text for x in n.iter('ActualMediaFilePath') if x.text and os.path.isabs(x.text))
        nested.update(x.get('ObjectURef') for x in n.findall('./SequenceSource/Sequence') if x.get('ObjectURef'))
    return sorted(paths),sorted(nested)
def effects(node):
    nodes=graph(node);names=[];params=[]
    for n in nodes:
        for tag in ['MatchName','FilterMatchName']:
            if n.findtext(tag):names.append(n.findtext(tag))
        if n.tag.endswith('Param'):
            params.append({'id':n.get('ObjectID'),'type':n.tag,**{tag:n.findtext(tag) for tag in ['Name','CurrentValue','StartKeyframe','IsTimeVarying','UnitsString'] if n.find(tag) is not None}})
    return {'effect_names':names,'raw_parameters':params}

seqs={};links=[];main_trans=[];mixers=[]
for uid,seq in objects.items():
    if seq.tag!='Sequence':continue
    rows=[];seqpaths=set();track_counts={}
    for gr in seq.findall('./TrackGroups/TrackGroup/Second'):
        group=ref(gr)
        if group is None or not group.tag.startswith(('Audio','Video')):continue
        kind='A' if group.tag.startswith('Audio') else 'V'
        for tr in group.findall('./TrackGroup/Tracks/Track'):
            track=ref(tr);label=kind+str(int(tr.get('Index'))+1);items=track.findall('./ClipTrack/ClipItems/TrackItems/TrackItem');track_counts[label]=len(items)
            if uid==evidence['sequence'] and kind=='A':
                chain=ref(track.find('./AudioTrack/ComponentOwner/Components'))
                mixers.append({'track':label,'track_type':track.tag,'state':{x.tag:x.text for x in track.iter() if len(x)==0 and any(k in x.tag.lower() for k in ['mute','solo','automation'])},**effects(chain)})
            for ir in items:
                item=ref(ir);ct=item.find('ClipTrackItem');sc=ref(ct.find('SubClip')) if ct is not None else None
                if sc is None:continue
                clip=ref(sc.find('Clip'));src=ref(clip.find('./Clip/Source')) if clip is not None else None
                paths,nests=source_info(src.get('ObjectID') or src.get('ObjectUID')) if src is not None else ([],[])
                seqpaths.update(paths);ti=ct.find('TrackItem')
                row={'id':ir.get('ObjectRef'),'track':label,'name':sc.findtext('Name'),'start':int(ti.findtext('Start','0'))/T,'end':int(ti.findtext('End','0'))/T,'source_in':int(clip.findtext('./Clip/InPoint','0'))/T if clip is not None else 0,'source_out':int(clip.findtext('./Clip/OutPoint','0'))/T if clip is not None else 0,'multicam':clip.findtext('./Clip/IsMulticam','false') if clip is not None else 'false','selected_track_index':clip.findtext('./Clip/SelectedTrackIndex') if clip is not None else None,'paths':paths,'nested_sequence_uids':nests}
                rows.append(row)
                for nest in nests:links.append({'parent_uid':uid,'child_uid':nest,**{k:v for k,v in row.items() if k not in ['paths','nested_sequence_uids']}})
            if uid==evidence['sequence']:
                for ir in track.findall('./ClipTrack/TransitionItems/TrackItems/TrackItem'):
                    item=ref(ir)
                    if item is not None:main_trans.append({'track':label,'id':ir.get('ObjectRef'),'xml':E.tostring(item,encoding='unicode'),'referenced_effects':effects(item)})
    seqs[uid]={'uid':uid,'name':seq.findtext('Name'),'tracks':track_counts,'duration_seconds':max((r['end'] for r in rows),default=0),'clips':rows,'direct_paths':sorted(seqpaths)}
reachable={evidence['sequence']};front=list(reachable)
while front:
    parent=front.pop()
    for link in links:
        if link['parent_uid']==parent and link['child_uid'] not in reachable:
            reachable.add(link['child_uid']);front.append(link['child_uid'])
paths=sorted(set(p for uid in reachable if uid in seqs for p in seqs[uid]['direct_paths']))
mainlinks=[l for l in links if l['parent_uid']==evidence['sequence']]
result={'source':evidence['source'],'source_sha256':evidence['source_sha256'],'main_uid':evidence['sequence'],'scope':'Structural reachability only. Includes unused ranges and unselected multicam angles within referenced sequences; not a flattened playback timeline.','all_sequence_count':len(seqs),'reachable_sequence_count':len(reachable),'main_nested_placements':len(mainlinks),'main_multicam_placements':sum(l['multicam']=='true' for l in mainlinks),'main_child_sequences':[{'uid':u,'name':seqs[u]['name'],'placements':sum(l['child_uid']==u for l in mainlinks)} for u in sorted(set(l['child_uid'] for l in mainlinks)) if u in seqs],'sequences':[seqs[u] for u in sorted(reachable) if u in seqs],'links':[l for l in links if l['parent_uid'] in reachable],'asset_references':[{'path':p,'exists':os.path.isfile(p)} for p in paths],'main_track_audio_effects':mixers,'main_transitions':main_trans,'limitations':['Does not resolve playback contributions, speed remapping, or nested in/out range clipping.','Track parameter values are raw project values, not calibrated dB.','No audio listening or Premiere render comparison performed.']}
Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps({k:result[k] for k in ['all_sequence_count','reachable_sequence_count','main_nested_placements','main_multicam_placements','main_child_sequences']},ensure_ascii=False))
print('referenced_paths',len(paths),'missing',sum(not os.path.isfile(p) for p in paths),'transitions',len(main_trans))
print('track_effects',[(m['track'],m['effect_names']) for m in mixers])
