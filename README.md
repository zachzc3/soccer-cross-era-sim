# Cross-Era Club Soccer Simulator

Pick any two club seasons from the top flights of England (1888 on), Spain (1928), Italy (1929), France (1933) and Germany's Bundesliga (1963), and play the game 10,000 times. Say, Sacchi's 1988–89 Milan against Guardiola's 2022–23 City. National teams have their own site, the [international soccer simulator](https://zachzc3.github.io/national-soccer-cross-era-sim/) ([repo](https://github.com/zachzc3/national-soccer-cross-era-sim)); old national-team links here forward to it. A companion to the [NFL](https://zachzc3.github.io/nfl-cross-era-sim/) and [college football](https://zachzc3.github.io/cfb-cross-era-sim/) simulators, with the same look.

Live: https://zachzc3.github.io/soccer-cross-era-sim/

## Tabs

- **Head to head** (`#sim/c/ac-milan-1988/manchester-city-2022/n`): a scoreboard with win, draw and loss odds, expected goals, the most likely score, a histogram of the 10,000 goal differences, the most common scores and a tale of the tape. Options:
  - venue: neutral or either side at home;
  - model: Elo, goals or a blend;
  - scoring: today's goals per game or either team's era;
  - format: a league game, or a knockout with extra time and penalties.

  Below that, a table of the best club seasons by era Elo (by league and span), which can be loaded into either slot. Every matchup has its own link. A season key is the year the season began: `2016` is 2016–17.
- **Elo by team** (`#elo/c/real-madrid,fc-barcelona/1928-2026`): up to three clubs game by game, raw or era Elo. Each line marks its peak (★), its low (▼) and its league titles (◆). A chart shows each league's average Elo by season.
- **Team history** (`#team/c/arsenal`): honours (league titles, domestic cups, European Cups and other European trophies), records and every season with finish, record, European games, Elo, era Elo and manager.
- **Season** (`#season/c/liverpool/2019`): every game with the pregame win and draw chance and the Elo change, plus the league table.
- **Managers** (`#managers/Arrigo_Sacchi`, `#managers/club/real-madrid`): every big-five manager Wikidata records with dates (1,357 people, 1,744 spells), each spell's league and European record from the games, titles won and his clubs' average era Elo. A sortable table of everyone.
- **Stadiums** (`#stadiums/arsenal`): the clubs' home grounds on one map, which zooms (wheel, pinch or the buttons) and fits itself to the club or league picked. Each dot is coloured by the club that played there longest and sized by home league games; grounds that have closed are faded. A table gives each ground's record and home edge (goals a game better than the two clubs' Elo predicted on a neutral field), with each ground's best and worst home seasons. A chart shows the home side's share of points by league and season.
- **Rivalries** (`#rivalries/real-madrid/fc-barcelona`): named rivalries from Wikidata, a hand list of derbies it lacks, and the pairs in the Know Rivalry fan surveys with their rivalry points (English clubs only: the other four leagues' surveys are still collecting data), or any two clubs. Each series has its record, longest and current runs, the series lead game by game, records by decade, the biggest upsets and every meeting.
- **Fanbase** (`#fanbase/1960/juventus`): a model of each club's following in the 802 NUTS-3 regions of England and Wales, Spain, Germany, Italy and France, for any season since 1888. The map shows each region's favourite club, or one club's share shaded; Play runs through the years, and the map zooms. Clubs are ranked by modelled fans and regions led. It is a model, not a survey (see below).
- **TV ratings** (`#ratings/ger`): the most-watched football broadcasts in the UK, Germany, France, Spain and Canada, from English Wikipedia's lists of most-watched broadcasts.
- **Cups** (`#cups/fa`, `#cups/ec/liverpool`): every final of the FA Cup, Copa del Rey, DFB-Pokal, Coppa Italia and Coupe de France, and of the European Cup/Champions League, Cup Winners' Cup, Fairs Cup, UEFA Cup/Europa League and Conference League: winner, score, runner-up, venue and what else the winner won that season (doubles and trebles), the clubs with the most titles, and one club's finals.
- **Titles** (`#titles/ita`): every league champion, sortable by season or by the champion's era Elo.
- **Upsets** (`#upsets`): the 100 biggest upsets by the winner's pregame chance, by competition, start year and team, and the share of league games won by the Elo underdog each season.

## Data

| Source | Used for | License |
| --- | --- | --- |
| [Soccerverse](https://github.com/schochastics/football-data) by David Schoch (`data/results/games.parquet`) | Every club result in Europe's top flights and the European cups, 1888 to 22 September 2025: dates, clubs, scores, extra time and penalties | ODC-BY 1.0 (attribution) |
| [openfootball](https://github.com/openfootball) (`england`, `espana`, `deutschland`, `italy`, `france`, `champions-league`) | 2025–26 results after Soccerverse ends | CC0 |
| ESPN's public scoreboard API (`site.api.espn.com`, read by `scripts/espn.py`) | 2026–27 league and Champions League results through 21 December 2026 | Scores are facts; not openly licensed |
| [Wikidata](https://www.wikidata.org) (SPARQL) | Club items; head coaches with start and end dates (P286 and the club's P286/P580/P582); home grounds with their dates (P115), location, capacity and opening and closing years; rivalries (items of the rivalry and derby classes with P1923) | CC0 |
| Eurostat GISCO, [NUTS 2016](https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics) 1:20 million TopoJSON, levels 0 and 3 | The map basemap (`europe.json`) and the fanbase regions (in `fanbase.json`) | © EuroGeographics for the administrative boundaries; reuse allowed with this credit |
| Eurostat, population on 1 January by NUTS-3 region (`demo_r_pjanaggr3`, 2019) | Each region's population in the fanbase model | CC BY 4.0 |
| English Wikipedia: "List of FA Cup finals", "List of Copa del Rey finals", "List of DFB-Pokal finals", "List of Coppa Italia finals", "List of Coupe de France finals", "List of European Cup and UEFA Champions League finals", "List of UEFA Cup Winners' Cup finals", "Inter-Cities Fairs Cup", "List of UEFA Cup and Europa League finals", "List of UEFA Conference League finals" | Cup finals (`cups.json`): season, winner, score, runner-up, venue | CC BY-SA 4.0 |
| [Know Rivalry](https://knowrivalry.com/leagues/) (Tyler & Cobbs, fan surveys) | Rivalry points each club's fans give their rivals, from the team pages of the Premier League, Championship, League One and League Two (fetched ten seconds apart, as its robots.txt asks) | CC BY-SA 4.0 |
| ESPN's public team API and logo CDN (`site.api.espn.com`, `a.espncdn.com`) | Club logos (`logos/`, 64-pixel PNGs) for clubs ESPN lists in the top two divisions since about 2001 | Trademarks of the clubs, shown small for identification only (as on the NFL and college football sites); clubs without one show their colour |
| English Wikipedia infoboxes (`scripts/fetch_crests.py`; article and file per club in `crests.json`) | Crests for the 73 clubs ESPN has no logo for, mostly clubs last in a top flight before about 2001 (`logos/`, 64 px); four early clubs with no crest on record (Andrea Doria, Liguria, Sampierdarenese, Troyes-Savinienne) show their colour. Also crests for 483 of the 503 European cup opponents from outside the five leagues (`logos/o-<slug of "Name (Country)">.png`) and 65 of the 75 cup finalists named without a link (`logos/c-<slug>.png`). Likely article titles are tried first, then a search whose hit must share a word with the club's name, with hand pins where the search lands on a city; Fairs Cup select sides and defunct clubs with no crest on record show a plain swatch | Trademarks of the clubs, shown small for identification |
| English Wikipedia: "List of most-watched television broadcasts" (its France, Germany and Spain sections), "… in the United Kingdom", "… in the United States" and "… in Canada" | TV audiences (`tv.json`): football entries only, figures as those articles quote BARB, AGF/GfK, Médiamétrie, Kantar and Numeris. The US list has no football rows and the Italian section none either | CC BY-SA 4.0 |

Club colours, display names, the merges of duplicate Soccerverse names and 24 rivalries Wikidata lacks (marked † on the page) are kept by hand in `scripts/clubs_meta.py` and `scripts/build_extras.py`. Fifteen clubs with no ground in Wikidata are placed at their town by hand (`scripts/build_fanbase.py`). Raw downloads live in `raw/` (git-ignored). No site was scraped; Wikipedia was read through the MediaWiki API with a generic User-Agent, at most 25 titles a request. Soccerverse's README asks users to let the author know they are using the data.

```
mkdir -p raw/sv raw/of raw/geo raw/wd raw/tv
curl -L -o raw/sv/games.parquet https://raw.githubusercontent.com/schochastics/football-data/master/data/results/games.parquet
python -I -c "import polars as pl; pl.read_parquet('raw/sv/games.parquet').write_csv('raw/sv/games.csv')"
B=https://raw.githubusercontent.com/openfootball
for s in 2025-26; do
  curl -L -o raw/of/eng-$s.txt $B/england/master/$s/1-premierleague.txt
  curl -L -o raw/of/esp-$s.txt $B/espana/master/$s/1-liga.txt
  curl -L -o raw/of/ger-$s.txt $B/deutschland/master/$s/1-bundesliga.txt
  curl -L -o raw/of/ita-$s.txt $B/italy/master/$s/1-seriea.txt
  curl -L -o raw/of/fra-$s.txt $B/france/master/france/${s}_fr1.txt
done
curl -L -o raw/of/cl-2025-26.txt $B/champions-league/master/2025-26/cl.txt
curl -L -o raw/geo/nuts0_2016.json https://gisco-services.ec.europa.eu/distribution/v2/nuts/topojson/NUTS_RG_20M_2016_4326_LEVL_0.json
curl -L -o raw/geo/nuts3_2016.json https://gisco-services.ec.europa.eu/distribution/v2/nuts/topojson/NUTS_RG_20M_2016_4326_LEVL_3.json
curl -L -o raw/geo/pop3.json "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_r_pjanaggr3?format=JSON&time=2019&sex=T&age=TOTAL&unit=NR&lang=en"
cp raw/geo/nuts0_2016.json europe.json

python -I -X utf8 -c "import sys; sys.path.insert(0,'scripts'); import espn; espn.fetch(2026,'raw/espn.csv')"
python -I -X utf8 scripts/build.py raw .            # clubs.json, games-{eng,esp,ger,ita,fra}.json, meta.json
# Wikidata: run scripts/allclubs.rq at query.wikidata.org and save the CSV as raw/wd/allclubs.csv, then
python -I -X utf8 scripts/fetch_wikidata.py match   # raw/wd/club_qids.json
python -I -X utf8 scripts/fetch_wikidata.py facts   # raw/wd/coaches.csv, venues.csv, clubinfo.csv, rivalries.csv
python -I -X utf8 scripts/build_extras.py           # managers.json, stadiums.json, rivalries.json
python -I -X utf8 scripts/build_upsets.py           # upsets.json
# cups: save each list above as raw/cups/<Title_with_underscores>.json from
#   https://en.wikipedia.org/w/api.php?action=parse&prop=text&format=json&redirects=1&page=<title>
python -I -X utf8 scripts/build_cups.py raw/cups    # cups.json
# Know Rivalry: save https://knowrivalry.com/team/<slug>/ pages as raw/kr/team-<slug>.html (10 s apart); build_extras reads them
python -I -X utf8 scripts/fetch_logos.py ids        # raw/logos/espn_teams.json
python -I -X utf8 scripts/fetch_logos.py match      # logos/*.png, logos.json (scripts/logo_manual.json pins ESPN ids by hand)
python -I -X utf8 scripts/fetch_crests.py           # crests for the clubs ESPN lacks -> logos/, logos.json, crests.json
python -I -X utf8 scripts/fetch_crests.py others    # crests for the European cup opponents -> logos/o-*.png
python -I -X utf8 scripts/fetch_crests.py cups      # crests for cup finalists outside the five leagues -> logos/c-*.png
python -I -X utf8 scripts/build_fanbase.py raw/geo  # fanbase.json
python -I -X utf8 scripts/build_tv.py raw/tv        # tv.json (raw/tv: the MediaWiki API answers for the lists above)
```

**Weekly refresh:** `python -I -X utf8 scripts/refresh.py` updates the current season from a fresh clone; the steps are in [REFRESH.md](REFRESH.md).

Bump `DATA_V` in `index.html` whenever a JSON file changes. Polars reads the parquet file (pyarrow is not needed). Run the scripts with `-X utf8` on Windows.

## Method

**Club Elo, across Europe.** One Elo runs over every top-flight league in Soccerverse (about 2,800 clubs and 690,000 games) plus the European Cup/Champions League and the Fairs Cup/UEFA Cup/Europa League. Only the five leagues' clubs are published, but the others matter: European games are the only link between leagues. The settings:

- K = 12, with a margin multiplier of 1 for one goal, 1.5 for two and (11 + goal difference)/8 beyond.
- Every summer each club moves a fifth of the way back to its league's mean.
- Promoted clubs come in at the rating of the clubs they replaced, then regress like everyone else. When a league grows, its extra newcomers start at the league mean.
- K and the regression were chosen by the Brier score of the win/draw/loss forecasts over a grid (best: K 10–12, regression 0.2, Brier 0.1476).

**Home advantage** is measured, not set. For each league season it comes from the home side's share of points (smoothed over five seasons), turned into Elo as 400·log10(p/(1−p)) with p held between 0.5 and 0.75. It reaches the cap of 190 Elo in La Liga in the 1970s, and falls to 20–60 in recent seasons, including the empty stadiums of 2020–21. A European home game uses the home club's league value. Finals are played at neutral grounds; the build finds them as the last match day of a cup season on which the two finalists play only each other.

**League levels before Europe.** Before 1955 there were no European cups, so each league's first level is a judgment. Each league starts where its average sat in seasons 5–15 after its first European season (one correction pass). The offsets added are England +17, Spain +25, Italy +14, France +4 and Germany +57. Germany's Oberliga years (1945–63) are in the data only to warm up the ratings; their results are about 60% complete, so the Bundesliga is published from 1963.

**Era Elo.** The big five have pulled away from the rest of Europe since the 1960s, so raw Elo rises with time. The simulator and the best-season lists use era Elo instead: a club's Elo minus the average of the five league means that season (smoothed over five seasons), plus 1500. 1500 is an average big-five club of its own season. This is the choice that makes cross-era games possible, and also the biggest assumption: it treats an average big-five club as equally good in every era. Modern superclubs still top the list (2016–17 Real Madrid, 2011–12 Real Madrid, 2019–20 Bayern, 2023–24 City) because the gap between the top and the middle of a league has widened.

**Goals model.** Each league season gets a Poisson attack/defence fit: home advantage, a three-game prior toward average and opponents' strength taken out. A club's goals rating is its league's mean plus 230 × (attack + defence), on the Elo scale. *Blend* averages it with era Elo.

**The simulation.** The rating gap D (plus home advantage when one side is at home) splits the expected goals as log(λA/λB) = D/230. The constant 230 is a Poisson maximum-likelihood fit to every big-five game since 1950. Their total is the scoring setting: today's big-five average (2.87 goals a game), or either team's league that season (4.4 in 1888–89). Goals are drawn from Poisson distributions. In a knockout, a draw gets 30 minutes of extra time (a third of each side's rate), then a coin-flip shootout.

**Seasons.** A season runs July to June, keyed by the year it began. In the COVID summer of 2020, league games until 15 August and cup games until 23 August count as 2019–20. Tables come from the results (points, then goal difference, then goals). Point deductions and stripped titles are not applied, so Juventus keep 2004–05 and 2005–06 and Marseille 1992–93 here. Penalty winners of drawn European finals are kept by hand in the page.

**Managers.** Wikidata records head coaches with dates, sometimes only the year (1 January). A spell entered twice is merged, keeping the precise date. A spell with no end runs to the next spell's start, or to today if it began in 2016 or later; otherwise it is dropped. A spell ends where the club's next spell begins, so each game counts for one manager. Coverage is good for famous clubs and recent decades and patchy elsewhere, for example Manchester United in the 1970s.

**Fanbase.** No openly licensed survey says where each club's supporters live, so this is a model, and every number in it is a judgment (the `FNP` object in `index.html`):

- The clubs counted for a season are those in the top flight at some point in the 30 seasons up to it (`window`). Each region splits its people among the clubs of its country's league.
- Pull: each top-flight season adds 0.1 (`wSeason`), a title 1 (`wTitle`), a top-four finish 0.25 (`wTop4`), a European Cup 1.5 and a lost final 0.5 (`wEuro`, `wEuroFinal`), another European trophy 0.5 (`wEuroOther`) and a domestic cup 0.3 (`wCup`). Honours fade by 0.97 a year (`decay`), seasons by 0.97 (`tdecay`). A club's pull is (1 + honours)^1 (`alpha`) × (1 + seasons)^0.5 (`beta`), and it fades by 0.93 a season while the club is out of the top flight (`fade`).
- Local share: pull × (distance to the club's ground + 15 km)^−2.2 (`d0`, `gamma`).
- National share: pull^1.2 (`kappa`), taken by 20% of each region (`nu`).
- Population is 2019's for every season, England and Wales stand in for the English league's country, and lower-league clubs are not in the data, so their fans are missing.
- These settings were tried against what is widely known: Bayern lead most of Germany but not the Ruhr, Bremen or Hamburg, Madrid lead most of Spain but not Catalonia, Juventus have a national following, and Liverpool, United, Arsenal and Chelsea split England.

The model's known weakness is London. Greater London's nine million people are split among a few clubs close together, which inflates Arsenal and Chelsea against the national followings of Manchester United and Liverpool. A larger `nu` or `kappa` corrects it at the cost of flattening every region.

**Upsets** rank wins by the winner's pregame chance from the Elo and Poisson model, with home advantage; draws don't count. Early English football had the widest gaps between clubs and a big home advantage, so its upsets top the all-time list.

## Known gaps

- Soccerverse's last game is 22 September 2025; openfootball fills in the rest of 2025–26, and ESPN has 2026–27, since openfootball stopped updating that season in the autumn of 2026. One promoted club, SV Elversberg, has no Soccerverse history, so its games are skipped and the 2026–27 Bundesliga table is missing them.
- A few Soccerverse rows record a shootout in the score. The 1999–2000 UEFA Cup final appears as Galatasaray 4–1 Arsenal, and the 2022–23 Europa League final as a 1–1 draw with no shootout; the page names Sevilla by hand.
- Cup finals come from Wikipedia's lists, not from the game data (Soccerverse has no domestic cups and no Cup Winners' Cup), so domestic cup and Cup Winners' Cup games are not in Elo; European Cup, Fairs Cup and UEFA Cup games are (the Conference League's are not yet). The 1904 Copa del Rey, won by walkover, has no final in the list's scores and is left out. Finalists outside the five leagues are named without a link.
- Five early or minor clubs have no Wikidata match (Andrea Doria, Atlético Tetuán, CA Paris, Cultural Leonesa, VfB Leipzig), so they have no managers or ground.
