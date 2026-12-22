#!/usr/bin/env python3
"""音のクリップのラベル（色）を、元の素材ファイルごとに付け替えて別名で保存する。

2026-12-09 ユーザー指定（全動画編集スキル共通）：音は基本アイリス。カメラ（録画した機材）が
複数ある時は、カメラごとに音のラベルを変える。Premiere の ExtendScript ではタイムライン上の
クリップのラベルを変えられず、プロジェクトの項目のラベルを変えても並べ済みのクリップには
反映されないため、このスクリプトでファイルを直接直す。

使い方:
  set_audio_labels.py SRC.prproj OUT.prproj --media '21-09-47=1' --media '21-09-44=6' [--item UID=1] [--default 1]
    --media  素材ファイルのパスに含まれる文字=ラベル番号。音のクリップ（AudioClip）すべてが対象。
    --default 素材ファイルから作った音のクリップで、どの --media にも当たらない物のラベル番号（省略時は変えない）。
    --item   ClipProjectItem の ObjectUID=ラベル番号（プロジェクトパネルの項目のラベルを直す時）。
    --video  映像のクリップ（VideoClip）を素材ファイルのパスで直す時（音の指定ではないので、普段は使わない）。
  ラベル番号：0 バイオレット / 1 アイリス / 2 カリブ海 / 3 ラベンダー / 4 セルレアン / 5 森林 / 6 ローズ /
             7 マンゴ / 8 パープル / 9 青 / 10 ティール / 11 マゼンタ / 12 タン / 13 緑 / 14 茶 / 15 黄
  色の値は Premiere の環境設定ファイルから読む（無ければ既定値）。シーケンスを元にした音（ネスト）は変えない。
  OUT が既にあれば書かない。書いた後は validate_prproj.py を通し、Premiere で開いて確かめる。
"""
import argparse, glob, gzip, os, re, sys
import xml.etree.ElementTree as E

DEFAULT_COLORS = {0: 14717094, 1: 13408882, 2: 10016297, 3: 14910691, 4: 14597935, 5: 5814353, 6: 10776567, 7: 3909357,
                  8: 9896087, 9: 16727100, 10: 8421376, 11: 15151847, 12: 9814478, 13: 2191389, 14: 1262987, 15: 6611682}


def label_colors():
    c = dict(DEFAULT_COLORS)
    prefs = sorted(glob.glob(os.path.expanduser('~/Documents/Adobe/Premiere Pro/*/Profile-*/Adobe Premiere Pro Prefs')))
    if prefs:
        t = open(prefs[-1], 'rb').read().decode('utf8', 'ignore')
        for k, v in re.findall(r'<BE\.Prefs\.LabelColors\.(\d+)>(\d+)<', t):
            c[int(k)] = int(v)
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--media', action='append', default=[])
    ap.add_argument('--item', action='append', default=[])
    ap.add_argument('--default', type=int, default=None)
    ap.add_argument('--video', action='append', default=[])
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit('refusing to overwrite ' + a.out)
    rules = [(p.rsplit('=', 1)[0], int(p.rsplit('=', 1)[1])) for p in a.media]
    items = {p.rsplit('=', 1)[0]: int(p.rsplit('=', 1)[1]) for p in a.item}
    vrules = [(p.rsplit('=', 1)[0], int(p.rsplit('=', 1)[1])) for p in a.video]
    col = label_colors()
    raw = gzip.decompress(open(a.src, 'rb').read()).decode('utf8')
    root = E.fromstring(raw)
    obj = {(x.get('ObjectID') or x.get('ObjectUID')): x for x in root if (x.get('ObjectID') or x.get('ObjectUID'))}

    def media_path(ac):
        s = ac.find('./Clip/Source')
        src = obj.get(s.get('ObjectRef')) if s is not None else None
        if src is None or src.tag not in ('AudioMediaSource', 'VideoMediaSource'):
            return None
        m = src.find('./MediaSource/Media')
        med = obj.get(m.get('ObjectURef') or m.get('ObjectRef')) if m is not None else None
        if med is None:
            return None
        return med.findtext('ActualMediaFilePath') or med.findtext('FilePath') or ''

    text = raw
    count = {}
    def put(tag, key, block_re, new_name, new_color):
        nonlocal text
        pat = re.compile(r'<%s Object(?:ID|UID)="%s"[^>]*>.*?</%s>' % (tag, re.escape(key), tag), re.S)
        ms = list(pat.finditer(text)); assert len(ms) == 1, (tag, key, len(ms))
        blk = ms[0].group(0)
        if block_re not in blk:
            print('ラベルの欄がないので飛ばした', tag, key); return False
        blk2 = re.sub(r'(<%s>)BE\.Prefs\.LabelColors\.\d+(</%s>)' % (re.escape(block_re), re.escape(block_re)), r'\g<1>%s\g<2>' % new_name, blk, count=1)
        if new_color is not None:
            blk2 = re.sub(r'(<asl\.clip\.label\.color>)\d+(</asl\.clip\.label\.color>)', r'\g<1>%d\g<2>' % new_color, blk2, count=1)
        text = text[:ms[0].start()] + blk2 + text[ms[0].end():]
        return True

    for ac in [x for x in root if x.tag == 'AudioClip']:
        p = media_path(ac)
        if p is None:
            continue
        lab = next((n for pat, n in rules if pat in p), a.default)
        if lab is None:
            continue
        if put('AudioClip', ac.get('ObjectID'), 'asl.clip.label.name', 'BE.Prefs.LabelColors.%d' % lab, col[lab]):
            count[(os.path.basename(p), lab)] = count.get((os.path.basename(p), lab), 0) + 1
    for vc in [x for x in root if x.tag == 'VideoClip']:
        p = media_path(vc)
        lab = next((n for pat, n in vrules if p and pat in p), None)
        if lab is None:
            continue
        if put('VideoClip', vc.get('ObjectID'), 'asl.clip.label.name', 'BE.Prefs.LabelColors.%d' % lab, col[lab]):
            count[('video ' + os.path.basename(p), lab)] = count.get(('video ' + os.path.basename(p), lab), 0) + 1
    for uid, lab in items.items():
        if put('ClipProjectItem', uid, 'Column.PropertyText.Label', 'BE.Prefs.LabelColors.%d' % lab, None):
            count[('item ' + uid, lab)] = 1
    E.fromstring(text)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'wb').write(gzip.compress(text.encode('utf8'), mtime=0))
    for k, v in sorted(count.items()):
        print(k, v)
    print('saved', a.out)


if __name__ == '__main__':
    main()
