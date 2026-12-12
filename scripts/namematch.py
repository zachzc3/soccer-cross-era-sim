"""Match openfootball club names to Soccerverse idents."""
import re, unicodedata

STOP = {'fc', 'afc', 'cf', 'ac', 'as', 'ssc', 'sc', 'us', 'acf', 'calcio', 'club', 'de', 'rc', 'rcd', 'cd', 'ud',
        'sd', 'ca', 'sco', 'ogc', 'aj', 'losc', 'tsg', 'vfb', 'vfl', 'sv', 'bc', 'cfc', 'fk', 'sk', 'kv', 'pae',
        'sfp', 'cp', 'e', 'the', 'and', 'clube', 'sport', 'lisboa', 'futbol', 'football', 'balompie', 'fsv', 'spvgg',
        'kf', 'nk', 'gnk', 'ks', 'ssd', 'spa', 'sa', 'sad', 'hsc', 'fcsb'}
TOKEN_FIX = {'munchen': 'munchen', 'monchengladbach': 'mgladbach', 'koln': 'koln', 'lyonnais': 'lyon',
             'internazionale': 'inter', 'saint-germain': 'psg', 'atletico': 'atletico', 'kobenhavn': 'kobenhavn'}

MANUAL = {  # openfootball name -> Soccerverse display name (looked up within the country)
    'Paris Saint-Germain': 'PSG', 'Paris Saint-Germain FC': 'PSG', 'Olympique Lyonnais': 'Olympique Lyon',
    'Olympique de Marseille': 'Olympique Marseille', 'FC Internazionale Milano': 'Inter', 'Milan': 'Milan',
    'AC Milan': 'Milan', 'AS Roma': 'Roma', 'Stade Brestois 29': 'Brest', 'Stade Brestois': 'Brest',
    'Stade Rennais FC 1901': 'Rennes', 'RC Strasbourg Alsace': 'Strasbourg', 'Racing Club de Lens': 'Lens',
    'Lille OSC': 'Lille', 'AS Monaco FC': 'Monaco', 'AS Monaco': 'Monaco', 'ES Troyes AC': 'Estac Troyes',
    'Club Atlético de Madrid': 'Atlético Madrid', 'Atlético de Madrid': 'Atlético Madrid',
    'Real Racing Club de Santander': 'Racing Santander', 'RC Deportivo La Coruña': 'Deportivo La Coruna',
    'Real Madrid C.F.': 'Real Madrid', 'Real Madrid CF': 'Real Madrid', 'RC Celta': 'Celta de Vigo',
    'RC Celta de Vigo': 'Celta de Vigo', 'Real Sociedad de Fútbol': 'Real Sociedad', 'Real Betis Balompié': 'Real Betis',
    'RCD Espanyol de Barcelona': 'Espanyol', 'RCD Espanyol': 'Espanyol', 'CA Osasuna': 'Osasuna',
    'Málaga CF': 'Malaga CF', 'Levante UD': 'Levante Ud', 'Getafe CF': 'Getafe', 'Girona FC': 'Girona',
    'RCD Mallorca': 'Mallorca', 'Rayo Vallecano de Madrid': 'Rayo Vallecano',
    'FC Bayern München': 'Bayern München', '1. FC Köln': '1 FC Koeln', 'Bayer 04 Leverkusen': 'Bayer Leverkusen',
    "Borussia Mönchengladbach": "Borussia M'gladbach", 'TSG 1899 Hoffenheim': 'Hoffenheim', 'SC Freiburg': 'Freiburg',
    'SV Werder Bremen': 'Werder Bremen', '1. FSV Mainz 05': 'Mainz 05', 'FC Augsburg': 'Augsburg',
    'VfB Stuttgart': 'Stuttgart', 'VfL Wolfsburg': 'Wolfsburg', '1. FC Union Berlin': 'Union Berlin',
    'FC St. Pauli': 'St. Pauli', '1. FC Heidenheim 1846': 'Heidenheim', 'VfL Bochum': 'Bochum',
    'Hertha BSC': 'Hertha BSC Berlin', '1. FC Nürnberg': '1 FC Nuernberg', '1. FC Kaiserslautern': '1 FC Kaiserslautern',
    'ACF Fiorentina': 'Acf Fiorentina', 'Fiorentina': 'Acf Fiorentina', 'Atalanta BC': 'Atalanta',
    'Bologna FC 1909': 'Bologna', 'Cagliari Calcio': 'Cagliari', 'Como 1907': 'Como', 'Genoa CFC': 'Genoa',
    'Juventus FC': 'Juventus FC', 'SS Lazio': 'Lazio', 'SSC Napoli': 'Napoli', 'Parma Calcio 1913': 'Parma',
    'Torino FC': 'Torino', 'US Lecce': 'Lecce', 'US Sassuolo Calcio': 'Sassuolo Calcio', 'Sassuolo': 'Sassuolo Calcio',
    'Udinese Calcio': 'Udinese', 'Venezia FC': 'Venezia', 'AC Monza': 'Monza', 'Cremonese': 'US Cremonese',
    'Pisa': 'Pisa SC', 'Hellas Verona FC': 'Hellas Verona',
    'Chelsea FC': 'Chelsea', 'Coventry City FC': 'Coventry City', 'Hull City AFC': 'Hull City',
    'Ipswich Town FC': 'Ipswich Town', 'Sunderland AFC': 'Sunderland Afc', 'Sunderland': 'Sunderland Afc',
    'Bournemouth': 'AFC Bournemouth', 'Burnley': 'Burnley FC', 'Burnley FC': 'Burnley FC', 'Arsenal': 'Arsenal FC',
    'Watford FC': 'Watford FC', 'Middlesbrough FC': 'Middlesbrough FC',
    'AJ Auxerre': 'Auxerre', 'Le Havre AC': 'Le Havre', 'OGC Nice': 'Nice', 'FC Nantes': 'Nantes', 'Toulouse FC': 'Toulouse',
    'Angers SCO': 'Angers SCO', 'FC Lorient': 'FC Lorient', 'FC Metz': 'FC Metz', 'Paris FC': 'Paris FC',
    'Le Mans FC': 'Le Mans FC', 'Olympique Marseille': 'Olympique Marseille',
    # Champions League opponents from other countries
    'PSV': 'PSV', 'AFC Ajax': 'Ajax', 'Sport Lisboa e Benfica': 'Benfica', 'Sporting Clube de Portugal': 'Sporting CP',
    'FC København': 'København', 'PAE Olympiakos SFP': 'Olympiakos Piraeus', 'Royale Union Saint-Gilloise': 'Union Saint-Gilloise',
    'Qarabağ Ağdam FK': 'Qarabağ', 'Paphos FC': 'Pafos', 'SK Slavia Praha': 'Slavia Praha', 'FK Bodø/Glimt': 'Bodø / Glimt',
    'Galatasaray SK': 'Galatasaray', 'Club Brugge KV': 'Club Brugge', 'FK Kairat': 'FK Kairat',
}

CODE2COUNTRY = {'ENG': 'England', 'ESP': 'Spain', 'GER': 'Germany', 'ITA': 'Italy', 'FRA': 'France', 'MCO': 'France',
                'NED': 'Netherlands', 'POR': 'Portugal', 'BEL': 'Belgium', 'DEN': 'Denmark', 'GRE': 'Greece',
                'AZE': 'Azerbaijan', 'CYP': 'Cyprus', 'CZE': 'Czech Republic', 'NOR': 'Norway', 'TUR': 'Turkey',
                'KAZ': 'Kazakhstan', 'SCO': 'Scotland', 'WAL': 'Wales'}


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = s.replace('oe', 'o').replace('ue', 'u').replace('ae', 'a')
    toks = [TOKEN_FIX.get(t, t) for t in re.findall(r"[a-z']+", s)]
    return {t for t in toks if t not in STOP and len(t) > 1} or set(toks)


def match(name, candidates):
    """candidates: dict display name -> ident (one country). Returns ident or None."""
    want = MANUAL.get(name, name)
    if want in candidates:
        return candidates[want]
    for disp, ident in candidates.items():
        if disp.lower() == want.lower():
            return ident
    a, best, bi = norm(want), 0, None
    for disp, ident in candidates.items():
        b = norm(disp)
        j = len(a & b) / len(a | b) if a | b else 0
        if j > best:
            best, bi = j, ident
    return bi if best >= 0.5 else None
