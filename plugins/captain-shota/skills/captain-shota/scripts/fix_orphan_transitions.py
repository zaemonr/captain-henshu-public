# クリップの切れ目に乗っていない音のつなぎ（クリップの途中や、クリップのない所に残ったトランジション）を外す。
# これが残ると再生が始まらず「Adobe プレイヤー (Player:55)」が出る（2026-12-12 アカウントを取り返す）。使い方: python3 fix_orphan_transitions.py 入力.prproj 出力.prproj [--list]
import sys,gzip,re
T=254016000000
src,dst=sys.argv[1],sys.argv[2]
s=gzip.open(src,"rb").read().decode("utf-8")
objs={m.group(3):(m.group(1),m.start(),m.end()) for m in re.finditer(r"\n\t<(\w+) (ObjectID|ObjectUID)=\"([^\"]+)\"[^>]*>.*?\n\t</\1>",s,re.S)}
def se(i):
    b=s[objs[i][1]:objs[i][2]]; a=re.search(r"<Start>(-?\d+)",b); e=re.search(r"<End>(-?\d+)",b); return (int(a.group(1)) if a else 0,int(e.group(1)))
drop=[]
for k,(t,a,e) in objs.items():
    if t!="AudioClipTrack": continue
    b=s[a:e]; ti=b.find("<TransitionItems")
    if ti<0: continue
    clips=[se(r) for r in re.findall(r"<TrackItem Index=\"\d+\" ObjectRef=\"(\d+)\"",b[:ti])]
    for r in re.findall(r"<TrackItem Index=\"\d+\" ObjectRef=\"(\d+)\"",b[ti:]):
        x,y=se(r)
        edge=any(x<=c[0]<=y or x<=c[1]<=y for c in clips)
        if not edge: drop.append((r,k,x/T,y/T))
for d in drop: print("外す",d[0],"%.3f-%.3f秒"%(d[2],d[3]),"トラック",d[1][:8])
if "--list" in sys.argv or not drop: sys.exit(0)
ids={d[0] for d in drop}
# つなぎの本体を消す（後ろから）
for i in sorted(ids,key=lambda i:-objs[i][1]): s=s[:objs[i][1]]+s[objs[i][2]:]
# トラックの一覧から外して番号を振り直す
def fix(m):
    body=m.group(2); refs=[r for r in re.findall(r"ObjectRef=\"(\d+)\"",body) if r not in ids]
    ind=re.match(r"\s*",body).group(0)
    return m.group(1)+"".join("%s<TrackItem Index=\"%d\" ObjectRef=\"%s\"/>"%(ind,n,r) for n,r in enumerate(refs))+m.group(3)
s=re.sub(r"(<TransitionItems Version=\"3\">\s*<TrackItems Version=\"1\">)(.*?)(\s*</TrackItems>)",fix,s,flags=re.S)
assert not any(("ObjectRef=\"%s\""%i) in s or ("ObjectID=\"%s\""%i) in s for i in ids)
gzip.open(dst,"wb").write(s.encode("utf-8")); print("書いた",dst)
