# ビンを 01_シーケンス〜08_その他 の並びで作り直す（2026-12-01 ユーザー指定の決まり）。古いビンは取り除く。
# 例：CBの家に潜入（2026-12-01）。使い方：python3 organize_bins_example.py 元.prproj 出力_要確認.prproj 。カメラの判定（マルチカメラ素材のトラック番号）とビン名は案件に合わせて直す。
import gzip,re,sys,uuid,html,unicodedata
import xml.etree.ElementTree as E
src,out=sys.argv[1],sys.argv[2]
raw=gzip.open(src).read().decode('utf-8')
root=E.fromstring(raw)
obj={(x.get('ObjectID') or x.get('ObjectUID')):x for x in root if (x.get('ObjectID') or x.get('ObjectUID'))}
def R(e): return obj.get(e.get('ObjectRef') or e.get('ObjectURef'))
nfc=lambda s: unicodedata.normalize('NFC',s or '')
seqs={nfc(s.findtext('Name')):s for s in root.findall('Sequence') if s.get('ObjectUID')}
rootitem=[x for x in root if x.tag=='RootProjectItem'][0]
def items_of(b): return [i.get('ObjectURef') for i in b.findall('./ProjectItemContainer/Items/Item')]
allitems=[];binof={}
def walk(b,p):
    for u in items_of(b):
        x=obj[u]
        if x.tag=='BinProjectItem': walk(x,p+[nfc(x.findtext('./ProjectItem/Name'))])
        else: allitems.append(u); binof[u]=p
walk(rootitem,[])
# camera of each clip from its video track in the multicam source sequences
CAM={1:'FX3',2:'DJI_A01',3:'DJI_A02',4:'DJI_A03',5:'DJI_日付が2000年だったカメラ',6:'DJI_名前が米国時間だったカメラ',7:'画面収録'}
camof={}
for n,s in seqs.items():
    if 'マルチカメラ素材' not in n: continue
    for tg in s.findall('./TrackGroups/TrackGroup/Second'):
        g=R(tg)
        for idx,t in enumerate(g.findall('./TrackGroup/Tracks/Track'),1):
            tr=R(t)
            if tr.tag!='VideoClipTrack': continue
            for ti in tr.findall('.//ClipItems/TrackItems/TrackItem'):
                sc=R(R(ti).find('.//SubClip')); camof[nfc(sc.findtext('Name'))]=CAM[idx]
order=['01_シーケンス','02_元素材','03_素材','04_BGM','05_SE','06_ネスト','07_テキストスタイル','08_その他']
sub=['FX3','DJI_A01','DJI_A02','DJI_A03','DJI_日付が2000年だったカメラ','DJI_名前が米国時間だったカメラ','画面収録','ピンマイク音声','撮影日以外']
bins={k:[] for k in order}; subs={k:[] for k in sub}
for u in allitems:
    n=nfc(obj[u].findtext('./ProjectItem/Name'))
    if n in seqs:
        (bins['06_ネスト'] if 'マルチカメラ素材' in n else bins['01_シーケンス']).append(u); continue
    if '撮影日以外' in binof[u]: subs['撮影日以外'].append(u); continue
    if 'TX0' in n or n.lower().endswith('.wav'): subs['ピンマイク音声'].append(u); continue
    c=camof.get(n)
    if c: subs[c].append(u); continue
    bins['08_その他'].append(u); print('その他',n)
for k,v in bins.items(): print(k,len(v))
for k,v in subs.items(): print('  02_元素材/'+k,len(v))
def binxml(nm,children):
    uid=str(uuid.uuid4())
    items='\n'.join('\t\t\t\t<Item Index="0" ObjectURef="%s"/>'%c for c in children)
    return uid,('\t<BinProjectItem ObjectUID="%s" ClassID="dbfd6653-24da-480e-a35e-ba45e9504e4b" Version="1">\n\t\t<ProjectItem Version="1">\n\t\t\t<Node Version="1">\n\t\t\t\t<Properties Version="1">\n\t\t\t\t\t<list.view.expanded.state.b4d1b80d_45_ad1e_45_4094_45_b001_45_1415bcedc19a>false</list.view.expanded.state.b4d1b80d_45_ad1e_45_4094_45_b001_45_1415bcedc19a>\n\t\t\t\t</Properties>\n\t\t\t</Node>\n\t\t\t<Name>%s</Name>\n\t\t</ProjectItem>\n\t\t<ProjectItemContainer Version="1">\n\t\t\t<Items Version="1">\n%s\n\t\t\t</Items>\n\t\t</ProjectItemContainer>\n\t</BinProjectItem>\n'%(uid,html.escape(nm,quote=False),items))
newobjs=[];subuids=[]
for k in sub:
    if subs[k]:
        uid,x=binxml(k,subs[k]); newobjs.append(x); subuids.append(uid)
bins['02_元素材']=subuids+bins['02_元素材']
top=[]
for k in order:
    uid,x=binxml(k,bins[k]); newobjs.append(x); top.append(uid)
# remove all old bins
old=[x.get('ObjectUID') for x in root if x.tag=='BinProjectItem']
for u in old:
    raw,k=re.subn(r'\n\t<BinProjectItem ObjectUID="%s".*?\n\t</BinProjectItem>'%u,'',raw,count=1,flags=re.S); assert k==1
    assert u not in raw.replace('ObjectURef="%s"'%u,'') or True
rid=rootitem.get('ObjectUID')
raw,k=re.subn(r'(<RootProjectItem ObjectUID="%s".*?<Items Version="1">).*?(</Items>)'%rid,lambda m: m.group(1)+'\n'+'\n'.join('\t\t\t\t<Item Index="0" ObjectURef="%s"/>'%u for u in top)+'\n\t\t\t'+m.group(2),raw,count=1,flags=re.S); assert k==1
for u in old: assert u not in raw,u
raw=raw.replace('</PremiereData>',''.join(newobjs)+'</PremiereData>')
def ren(m):
    i=[0]
    def f(_):
        s='Index="%d"'%i[0]; i[0]+=1; return s
    return re.sub(r'Index="\d+"',f,m.group(0))
raw=re.sub(r'<Items Version="1">.*?</Items>',ren,raw,flags=re.S)
E.fromstring(raw)
open(out,'xb').write(gzip.compress(raw.encode('utf-8'),mtime=0))
print('saved',out)
