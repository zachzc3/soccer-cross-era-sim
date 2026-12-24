# Refreshing the club soccer sim

`scripts/refresh.py` does the work for the current season: results in the five leagues and the Champions League, Elo, tables, upsets, stadium records and managers. It runs from a fresh clone, needs Python 3 and `polars` (`pip install polars`), and takes one to two minutes.

Only these files may change: `clubs.json`, `meta.json`, `games-*.json`, `upsets.json`, `stadiums.json`, `managers.json`, the `DATA_V` line in `index.html` and the "results through" date in `README.md`.

## 1. Start clean

`git status --short`, then `git pull --ff-only` on `main`. If tracked files have uncommitted changes, stop and report.

## 2. Run it

```
python3 -I -X utf8 scripts/refresh.py
```

Read the last line:

- **`UPDATED`**: go on to step 3.
- **`NOTHING NEW`**: stop and report that. Make no commit.
- **`STOPPED, nothing changed`**: report the message exactly. Don't edit the data by hand, add a club name or loosen a check to get past it.
- **`SEASON OVER`** (above the last line): publish any update, then report that the weekly schedule can stop until a new season is set up.

If the report says Wikidata could not be read, still publish, and say the managers weren't checked.

## 3. Check before committing

- `git diff --stat` lists only the files named above.
- For at least three clubs in each league, games played and points match ESPN's table (`https://site.api.espn.com/apis/v2/sports/soccer/eng.1/standings?season=2026`; also `esp.1`, `ger.1`, `ita.1`, `fra.1`). Bundesliga clubs are short their games against SV Elversberg, which are skipped.
- Any "Corrected" result and the manager changes in the report are mentioned in yours.
- Serve the folder (`python3 -m http.server`) and open it in a real browser at 375 px and at desktop width: `#sim`, `#elo/c/arsenal/2020-2026`, `#managers`, `#stadiums`, `#upsets`. No console errors and no sideways scrolling. A missing `/projects.js` is expected locally; it belongs to the main site. If no browser is available, say the check was not done.

If a check fails, run `git checkout -- .` and report instead of publishing.

## 4. Publish

Stage the changed files by name, commit as "Weekly data refresh: games through <Month D, YYYY>", and push to `main`. If the push is refused, stop and report the exact error. Never force-push, and don't leave the update on another branch without saying so.

Then fetch https://zachzc3.github.io/soccer-cross-era-sim/meta.json every 15 seconds, for up to 5 minutes, until `lastDate` is the new date.

## 5. Report

A few plain lines: how many games were added, the manager changes, the date the data runs through, what was checked, whether anything was pushed, whether the live page was confirmed, and anything skipped.

## Starting a new season

Done by hand, because promoted clubs change the club list: add their ESPN names to `scripts/espn.py` and their Wikidata ids to `scripts/club_qids.json`, set `lastSeason` in `meta.json`, extend the 2026 season ranges in `index.html`, and rebuild whatever is numbered by club if one is new to the site. `scripts/espn.py` must also keep the finished 2026–27 season, since openfootball's files for it are incomplete.

Also by hand: crests, the fanbase map, cup finals, rivalries and TV ratings.
