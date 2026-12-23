# Audio University Video Finder

A static search page for Audio University's YouTube library. Members type a question and get the videos that cover it, with links that jump to the exact moment.

Live: https://audiouniversityonline-sketch.github.io/video-search/ (GitHub Pages, branch `main`, root folder)
Embedded in Circle with `circle-embed-snippet.html` (Custom HTML block).

## Files
- `index.html`: the page. Search runs in the browser; no server and no API calls.
- `data.json`: one record per video: id, title, date, duration, views, summary, topic tags, gear/brands, key moments `[seconds, description]`.
- `syn.json`: caption misspelling map (variant to canonical) so "Newman" finds Neumann.
- `clips.json`: one record per video or Short on the Clips channel (@audiouniversityclips): id, title, length, date when known, Short flag. Shown in their own "Short clips" box so a clip never duplicates the full video it came from.
- `clips_tr.json`: clip transcripts in the same form as `transcripts.json`. Empty until clip captions are added.
- `guides.json`: the free guides, checklists and tools from the Circle Resources space, with the topics each one covers. Shown in their own "Free resources" box under the third video. Cover pictures are in `assets/guides/`.
- `build_data.py`: rebuilds `data.json` and `syn.json` from the index sheet export and the caption glossary.

## Where the data comes from
- Index sheet "Transcript Library Index" (Google Sheet `1O_fFGkIZ4Tq1rdqueI1K6m6BNC0X1frTMsEDV5yzLcE`): one row per video, columns video_id through caption_misspellings. Key moments (column M) are checked against the timestamped transcripts in Drive (Production > YouTube Transcript Library).
- Caption glossary: `_Caption Glossary.md` in the same Drive folder.

## Updating
1. Export the sheet's values (A1:O) to `index_all.json` as a list of row objects keyed by the header row.
2. `python3 build_data.py index_all.json "_Caption Glossary.md"`
3. Commit and push `data.json` and `syn.json`. GitHub Pages redeploys in about a minute.

Links back up 2 seconds from each caption line so a clip starts cleanly. Caption lines are about 15 seconds apart, so a link can land a few seconds before the exact sentence.

## Updating the data

`data.json` is built from the Transcript Library Index sheet. From the repo root:

    python3 tools/build_data.py sheet.json

where `sheet.json` is the sheet's values (A1:O, header row first). `syn.json` only changes when the caption glossary is passed as a second argument.

## Clips

`clips.json` is updated every Monday by `.github/workflows/update-clips.yml`, which runs `tools/update_clips.py` (yt-dlp lists the channel's Videos and Shorts tabs; the RSS feed adds exact dates for the newest uploads). It can also be run by hand from the Actions tab.

Clip search uses titles until transcripts are added. GitHub's machines can list the channel but YouTube blocks them from reading captions, so clip transcripts come from vidIQ (or any other source) as `.md` files in the same format as the main library (`video_id:` front matter, `[m:ss]` caption lines). Then:

    python3 tools/build_transcripts.py --clips --missing     # clip ids that still need a transcript
    python3 tools/build_transcripts.py --clips CLIP_TRANSCRIPT_DIR

and commit `clips_tr.json`.

## Free resources

`guides.json` holds one entry per free guide, checklist or tool. To add one:

1. Copy an existing entry and change `id`, `title`, `kind`, `note` (one short line on what's inside) and `circle` (the resource's page in the Circle Resources space).
2. List the searches it should answer. A `main` topic counts in any search that names it: "eq" matches "eq settings for vocals". An `also` topic counts only when it makes up more than half of the search, so "microphone" doesn't match "wireless microphones". Plurals and -ing forms match on their own. List only topics the resource really covers.
3. Save its cover as `assets/guides/<id>.jpg`, 480 x 270.

A search shows the two best matches, with a button for the rest. A search that matches nothing shows no box. Clicks are logged as `GUIDE:<id>`.

`links` at the top of the file sets where every resource opens: `circle` is its page in Circle, which opens without signing in. `signup` is the email sign-up page on audiouniversityonline.com for the ones that have one, and Circle for the rest.

Only list what is live in the Resources space. Members-only resources stay out.
