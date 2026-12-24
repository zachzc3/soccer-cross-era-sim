"""Results of the current season from ESPN's public scoreboard API, for the leagues' 2026-27 season on.

openfootball, used through 2025-26, stopped updating its 2026-27 files in the autumn of 2026.

Every club is named in TEAMS by hand: loose matching mixes up clubs (it read "Deportivo" as Alaves). A club that isn't
listed stops the fetch. None marks a club with no Soccerverse history, whose games are skipped.
"""
import csv
import datetime
import json
import time
import urllib.request

API = 'https://site.api.espn.com/apis/site/v2/sports/soccer/{}/scoreboard?dates={}&limit=300'
COMPS = {'england': 'eng.1', 'spain': 'esp.1', 'germany': 'ger.1', 'italy': 'ita.1', 'france': 'fra.1',
         'UEFA CL': 'uefa.champions'}
STATUS = {'STATUS_FULL_TIME': 'F', 'STATUS_FINAL_AET': 'E', 'STATUS_FINAL_PEN': 'P'}
TEAMS = {}
for country, names in {
    'England': {'Arsenal': 'Arsenal FC', 'Sunderland': 'Sunderland Afc', **{n: n for n in (
        'AFC Bournemouth', 'Aston Villa', 'Brentford', 'Brighton & Hove Albion', 'Chelsea', 'Coventry City',
        'Crystal Palace', 'Everton', 'Fulham', 'Hull City', 'Ipswich Town', 'Leeds United', 'Liverpool',
        'Manchester City', 'Manchester United', 'Newcastle United', 'Nottingham Forest', 'Tottenham Hotspur')}},
    'Spain': {'Alavés': 'Deportivo Alavés', 'Barcelona': 'FC Barcelona', 'Celta Vigo': 'Celta de Vigo',
              'Deportivo': 'Deportivo La Coruna', 'Elche': 'Elche CF', 'Levante': 'Levante Ud', 'Málaga': 'Malaga CF',
              **{n: n for n in ('Athletic Club', 'Atlético Madrid', 'Espanyol', 'Getafe', 'Osasuna', 'Racing Santander',
                                'Rayo Vallecano', 'Real Betis', 'Real Madrid', 'Real Sociedad', 'Sevilla', 'Valencia',
                                'Villarreal')}},
    'Germany': {'1. FC Union Berlin': 'Union Berlin', 'Bayern Munich': 'Bayern München', 'FC Augsburg': 'Augsburg',
                'Borussia Mönchengladbach': "Borussia M'gladbach", 'FC Cologne': '1 FC Koeln', 'Hamburg SV': 'Hamburger SV',
                'Mainz': 'Mainz 05', 'SC Freiburg': 'Freiburg', 'SV Elversberg': None, 'Schalke 04': 'FC Schalke 04',
                'TSG Hoffenheim': 'Hoffenheim', 'VfB Stuttgart': 'Stuttgart',
                **{n: n for n in ('Bayer Leverkusen', 'Borussia Dortmund', 'Eintracht Frankfurt', 'RB Leipzig',
                                  'SC Paderborn 07', 'Werder Bremen')}},
    'Italy': {'AC Milan': 'Milan', 'AS Roma': 'Roma', 'Fiorentina': 'Acf Fiorentina', 'Frosinone': 'Frosinone Calcio',
              'Internazionale': 'Inter', 'Juventus': 'Juventus FC', 'Sassuolo': 'Sassuolo Calcio',
              **{n: n for n in ('Atalanta', 'Bologna', 'Cagliari', 'Como', 'Genoa', 'Lazio', 'Lecce', 'Monza', 'Napoli',
                                'Parma', 'Torino', 'Udinese', 'Venezia')}},
    'France': {'AJ Auxerre': 'Auxerre', 'AS Monaco': 'Monaco', 'Angers': 'Angers SCO', 'Le Havre AC': 'Le Havre',
               'Le Mans': 'Le Mans FC', 'Lorient': 'FC Lorient', 'Lyon': 'Olympique Lyon',
               'Marseille': 'Olympique Marseille', 'Paris Saint-Germain': 'PSG', 'Stade Rennais': 'Rennes',
               'Troyes': 'Estac Troyes', **{n: n for n in ('Brest', 'Lens', 'Lille', 'Nice', 'Paris FC', 'Strasbourg',
                                                           'Toulouse')}},
    # Champions League opponents
    'Austria': {'LASK Linz': 'LASK'}, 'Azerbaijan': {'Sabah FK': 'Sabah'}, 'Belgium': {'Club Brugge': 'Club Brugge'},
    'Czech Republic': {'Slavia Prague': 'Slavia Praha'}, 'Greece': {'AEK Athens': 'AEK Athens'},
    'Netherlands': {'Feyenoord Rotterdam': 'Feyenoord', 'PSV Eindhoven': 'PSV'},
    'Norway': {'Bodo/Glimt': 'Bodø / Glimt', 'Viking FK': 'Viking'},
    'Portugal': {'FC Porto': 'Porto', 'Sporting CP': 'Sporting CP'}, 'Slovakia': {'Slovan Bratislava': 'Slovan Bratislava'},
    'Turkey': {'Fenerbahce': 'Fenerbahçe', 'Galatasaray': 'Galatasaray'}, 'Ukraine': {'Shakhtar Donetsk': 'Shakhtar Donetsk'},
}.items():
    for espn, sv in names.items():
        TEAMS[espn] = sv and f'{sv} ({country})'


def get(url):
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'sports-history-data-builder/1.0'})
            return json.loads(urllib.request.urlopen(req, timeout=60).read())
        except Exception as e:
            err = e
            time.sleep(3 * (k + 1))
    raise RuntimeError(f'could not read {url}: {err}')


def fetch(season, path):
    """Write the finished games of season (its start year) to path; returns the number of games skipped."""
    today = datetime.date.today()
    months = [(season, m) for m in range(8, 13)] + [(season + 1, m) for m in range(1, 7)]
    rows, skipped = {}, 0
    for comp, code in COMPS.items():
        for y, m in months:
            if (y, m) > (today.year, today.month):
                break
            events = get(API.format(code, f'{y}{m:02}'))['events']
            if len(events) >= 300:
                raise RuntimeError(f'{comp} {y}-{m:02}: more games than one request returns')
            for e in events:
                st = e['status']['type']
                if not st['completed'] or e['season']['year'] != season:
                    continue
                if st['name'] not in STATUS:
                    print(f"not counted ({st['name']}): {e['date'][:10]} {e['name']}")
                    continue
                side = {c['homeAway']: c for c in e['competitions'][0]['competitors']}
                names = [side[s]['team']['displayName'] for s in ('home', 'away')]
                for n in names:
                    if n not in TEAMS:
                        raise RuntimeError(f'{n!r} ({comp}) is not in TEAMS in scripts/espn.py')
                h, a = (TEAMS[n] for n in names)
                if not h or not a:
                    skipped += 1
                    continue
                rows[e['id']] = [e['date'][:10], comp, h, a, int(side['home']['score']), int(side['away']['score']),
                                 STATUS[st['name']]]
            time.sleep(0.3)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['date', 'competition', 'home', 'away', 'gh', 'ga', 'full_time'])
        w.writerows(sorted(rows.values()))
    return skipped
