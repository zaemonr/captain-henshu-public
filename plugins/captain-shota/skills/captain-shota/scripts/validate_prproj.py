#!/usr/bin/env python3
"""Check a .prproj for the structural rules Premiere's own saves follow. Read-only.

Exit 0 means no rule was broken. It does not prove that Premiere opens the file
or draws it correctly; that still has to be confirmed in Premiere.
"""
import argparse
import collections
import gzip
import sys
import xml.etree.ElementTree as E


def check(path):
    errors = []
    root = E.fromstring(gzip.decompress(open(path, 'rb').read()))
    objects = {}
    for x in root:
        key = x.get('ObjectID') or x.get('ObjectUID')
        if not key:
            continue
        if key in objects:
            errors.append(f'duplicate object id: {key}')
        objects[key] = x

    # Project holds its own view-state objects in a separate ID scope.
    for key, x in objects.items():
        if x.tag == 'Project':
            continue
        for c in x.iter():
            for attr in ('ObjectRef', 'ObjectURef'):
                ref = c.get(attr)
                if ref and ref not in objects:
                    errors.append(f'unresolved {attr} {ref} in {x.tag} {key}')

    # Each audio track must be listed as a source of its sequence's master track.
    # A missing track opens fine but crashes Premiere when audio starts (2026-11-04).
    for seq in root.findall('Sequence'):
        for g in seq.findall('./TrackGroups/TrackGroup/Second'):
            group = objects.get(g.get('ObjectRef'))
            if group is None or group.tag != 'AudioTrackGroup':
                continue
            tracks = [t.get('ObjectURef') for t in group.findall('./TrackGroup/Tracks/Track')]
            master = objects.get(group.find('MasterTrack').get('ObjectRef'))
            inlet = objects.get(master.find('Inlet').get('ObjectRef')) if master is not None and master.find('Inlet') is not None else None
            listed = [s.get('ObjectURef') for s in inlet.findall('./Sources/Source')] if inlet is not None else []
            if inlet is not None and set(tracks) != set(listed):
                errors.append(f'audio tracks and master sources differ in sequence {seq.findtext("Name")}: tracks={len(tracks)} sources={len(listed)}')

    # A shared binary is stored once, at its first occurrence in the file.
    # Later occurrences are empty elements that point at it through the hash.
    seen = set()
    orphan = collections.Counter()
    late = collections.Counter()
    filled = set()
    for x in root:
        for c in x.iter():
            h = c.get('BinaryHash')
            if h and (c.text or '').strip():
                filled.add(h)
    for x in root:
        for c in x.iter():
            h = c.get('BinaryHash')
            if not h:
                continue
            has_payload = bool((c.text or '').strip())
            if h not in seen and not has_payload:
                (late if h in filled else orphan)[f'{h} ({c.tag} in {x.tag})'] += 1
            seen.add(h)
    for name, n in orphan.items():
        errors.append(f'BinaryHash has no payload anywhere: {name}, first of {n}')
    for name in late:
        errors.append(f'BinaryHash payload appears after its first use: {name}')
    return errors, len(objects), len(seen)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('projects', nargs='+')
    a = p.parse_args()
    failed = False
    for path in a.projects:
        errors, n_obj, n_hash = check(path)
        print(f'{"NG" if errors else "OK"} {path} objects={n_obj} shared_binaries={n_hash} errors={len(errors)}')
        for e in errors[:20]:
            print('  ' + e)
        failed = failed or bool(errors)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
