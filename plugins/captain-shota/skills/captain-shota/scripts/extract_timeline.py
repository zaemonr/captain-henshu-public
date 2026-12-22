import gzip,xml.etree.ElementTree as E,json,collections,os
import argparse
p=argparse.ArgumentParser();p.add_argument('project');p.add_argument('output');p.add_argument('--sequence',default='3b80e0f7-41d3-4fe2-97a8-29c513e3dbb9');a=p.parse_args()
P=a.project
r=E.fromstring(gzip.decompress(open(P,'rb').read()));d={x.get('ObjectID') or x.get('ObjectUID'):x for x in r if x.get('ObjectID') or x.get('ObjectUID')};T=254016000000
seq=d[a.sequence]
def ref(e):
 return d.get(e.get('ObjectRef') or e.get('ObjectURef')) if e is not None else None
def walk(e,depth=0,seen=None):
 if e is None or depth>8:return []
 seen=set() if seen is None else seen
 k=e.get('ObjectID') or e.get('ObjectUID')
 if k in seen:return []
 if k:seen.add(k)
 out=[e]
 for c in e.iter():
  if c is e:continue
  if c.tag in ['MasterClip','Markers','Sequence']:continue
  v=ref(c)
  if v is not None:out+=walk(v,depth+1,seen)
 return out
rows=[];trackinfo=[]
for gref in seq.findall('./TrackGroups/TrackGroup/Second'):
 g=ref(gref);kind='A' if g.tag.startswith('Audio') else 'V'
 for tr in g.findall('./TrackGroup/Tracks/Track'):
  track=ref(tr);label=kind+str(int(tr.get('Index'))+1);cnt=0
  for ir in track.findall('./ClipTrack/ClipItems/TrackItems/TrackItem'):
   item=ref(ir);ct=item.find('./ClipTrackItem'); ti=ct.find('./TrackItem');sc=ref(ct.find('SubClip'))
   if sc is None:continue
   clip=ref(sc.find('Clip'));source=ref(clip.find('./Clip/Source')) if clip is not None else None
   nodes=walk(source);paths=sorted(set(e.text for n in nodes for e in n.iter('ActualMediaFilePath') if e.text))
   effects=walk(ref(ct.find('./ComponentOwner/Components')))
   row={'id':ir.get('ObjectRef'),'track':label,'start':int(ti.findtext('Start','0'))/T,'end':int(ti.findtext('End','0'))/T,'name':sc.findtext('Name'),'paths':paths,'effects_xml':'\n'.join(E.tostring(x,encoding='unicode') for x in effects),'source_in':int(clip.findtext('./Clip/InPoint','0'))/T if clip is not None else 0,'disabled':item.findtext('.//Disabled','false')}
   rows.append(row);cnt+=1
  trackinfo.append({'track':label,'count':cnt})
json.dump({'source':P,'sequence':seq.get('ObjectUID'),'tracks':trackinfo,'rows':rows},open(a.output,'w'),ensure_ascii=False)
print('clips',len(rows))
