"""Update clips.json with the Clips channel's videos and Shorts.

Usage: python3 tools/update_clips.py [--dates DATES.json] [--from-lists VIDEOS.txt SHORTS.txt]

Clips are kept in their own file so a clip never shows up as a duplicate of the
full video it was cut from. The page shows them in a separate "Short clips" box.

Each run lists the channel's Videos and Shorts tabs with yt-dlp (titles, ids and
lengths only, no downloads) and reads the channel's RSS feed for exact publish
dates of the newest uploads. Existing entries are kept, titles are refreshed,
and new clips are added. Nothing is ever removed automatically.

--dates takes a JSON object {video_id: "YYYY-MM-DD"} to fill in known dates.
--from-lists reads pre-made "id|title|duration|date" lists instead of running yt-dlp.

Clip transcripts are separate: see tools/build_transcripts.py --clips.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

CHANNEL_ID = 'UCOpFuLoOxCdd69LaiPVndmQ'  # @audiouniversityclips
TABS = {'videos': 0, 'shorts': 1}
OUT = 'clips.json'


def list_tab(tab):
    url = f'https://www.youtube.com/channel/{CHANNEL_ID}/{tab}'
    res = subprocess.run(
        ['yt-dlp', '--flat-playlist', '--print', '%(id)s|%(title)s|%(duration)s|%(upload_date)s', url],
        capture_output=True, text=True, timeout=600)
    if res.returncode != 0 and not res.stdout.strip():
        raise RuntimeError(f'yt-dlp could not list the {tab} tab: {res.stderr.strip()[-500:]}')
    return res.stdout.splitlines()


def rss_dates():
    try:
        url = f'https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}'
        xml = urllib.request.urlopen(url, timeout=30).read().decode('utf-8', 'replace')
    except Exception as exc:  # noqa: BLE001 - dates are optional
        print(f'  RSS feed not read ({exc}); keeping known dates only', file=sys.stderr)
        return {}
    out = {}
    for entry in re.findall(r'<entry>(.*?)</entry>', xml, re.S):
        vid = re.search(r'<yt:videoId>([^<]+)</yt:videoId>', entry)
        pub = re.search(r'<published>(\d{4}-\d{2}-\d{2})', entry)
        if vid and pub:
            out[vid.group(1)] = pub.group(1)
    return out


def parse(line, short):
    parts = line.split('|')
    if len(parts) < 4 or not re.fullmatch(r'[\w-]{11}', parts[0]):
        return None
    vid, dur, date = parts[0], parts[-2], parts[-1]
    title = re.sub(r'(\s+#\w+)+\s*$', '', '|'.join(parts[1:-2])).strip()
    rec = {'id': vid, 't': title}
    if dur not in ('NA', 'None', '') and re.fullmatch(r'\d+(\.\d+)?', dur):
        rec['sec'] = int(float(dur))
    if re.fullmatch(r'\d{8}', date):
        rec['d'] = f'{date[:4]}-{date[4:6]}-{date[6:]}'
    if short:
        rec['sh'] = 1
    return rec


def main(argv):
    dates = {}
    lists = None
    i = 0
    while i < len(argv):
        if argv[i] == '--dates':
            dates = json.load(open(argv[i + 1]))
            i += 2
        elif argv[i] == '--from-lists':
            lists = argv[i + 1:i + 3]
            i += 3
        else:
            sys.exit(__doc__)

    existing = {c['id']: c for c in json.load(open(OUT))} if os.path.exists(OUT) else {}
    found = []
    for tab, short in TABS.items():
        lines = open(lists[short]).read().splitlines() if lists else list_tab(tab)
        found += [r for r in (parse(l, short) for l in lines) if r]
    if not found:
        sys.exit('No clips listed; leaving clips.json unchanged.')
    if not lists:
        dates = {**dates, **rss_dates()}

    added = 0
    for rec in found:
        old = existing.get(rec['id'])
        if old:
            old['t'] = rec['t']
            for k in ('sec', 'sh'):
                if k in rec:
                    old[k] = rec[k]
        else:
            existing[rec['id']] = old = rec
            added += 1
        if not old.get('d') and dates.get(rec['id']):
            old['d'] = dates[rec['id']]

    # Keep the channel's own order (newest first within each tab); clips no longer listed go last.
    order = {r['id']: n for n, r in enumerate(found)}
    clips = sorted(existing.values(), key=lambda c: order.get(c['id'], len(order)))
    json.dump(clips, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(clips)} clips ({added} new, {sum(1 for c in clips if c.get("sh"))} Shorts, '
          f'{sum(1 for c in clips if c.get("d"))} with dates)')


if __name__ == '__main__':
    main(sys.argv[1:])
