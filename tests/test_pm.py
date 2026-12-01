"""PropsMadness cheat-sheet picks: matched to box scores by sheet name + team and graded overnight."""
import datetime as dt

from jobs import pm
from tests.test_jobs import FakeDB


def row(name, team, pid, stats, dnp=False, date='2026-11-30'):
    from jobs.common import norm
    return {'league': 'nba', 'date': date, 'player_id': pid, 'name': name, 'name_norm': norm(name), 'team_ab': team, 'dnp': dnp, 'stats': stats}


ROWS = [row('Grayson Allen', 'CHA', '1', {'ast': 5}), row('Grant Williams', 'CHA', '2', {'ast': 1}), row('Shai Gilgeous-Alexander', 'OKC', '3', {'ast': 6}),
        row('Mikel Brown Jr.', 'BKN', '4', {'ast': 3}), row('Jalen Williams', 'OKC', '5', {'pts': 20}), row('Kenrich Williams', 'OKC', '6', {'pts': 9}),
        row('Marvin Johnson Jr.', 'DAL', '7', {'pts': 6, 'fg3': 1}), row('Alperen Sengun', 'HOU', '8', {}, dnp=True)]


def test_find_sheet_names():
    assert pm.find(ROWS, 'G. Allen', 'CHA')['player_id'] == '1'
    assert pm.find(ROWS, 'S. Gilgeous-Alexander', 'OKC')['player_id'] == '3'
    assert pm.find(ROWS, 'Mikel Brown Jr.', 'BKN')['player_id'] == '4'
    assert pm.find(ROWS, 'K. Williams', 'OKC')['player_id'] == '6'   # first initial picks the right Williams
    assert pm.find(ROWS, 'Williams', 'OKC') is None                   # ambiguous: left for the next run, not guessed
    assert pm.find(ROWS, 'Nobody', 'CHA') is None


def test_grade_doc():
    doc = {'picks': [{'market': 'ast', 'side': 'over', 'player': 'G. Allen', 'team': 'CHA', 'line': 3.5, 'hr': {'line': 5.5}},
                     {'market': 'ast', 'side': 'under', 'player': 'Mikel Brown Jr.', 'team': 'BKN', 'line': 3.5},
                     {'market': 'pts', 'side': 'under', 'player': 'M. Johnson Jr.', 'team': 'DAL', 'line': 6.0},
                     {'market': 'ast', 'side': 'under', 'player': 'Alperen Sengun', 'team': 'HOU', 'line': 6.5},
                     {'market': 'pts', 'side': 'over', 'player': 'J. Murray', 'team': 'DEN', 'line': 22.5}]}
    doc['picks'].append({'market': 'pts', 'side': 'over', 'player': 'V. Wembanyama', 'team': 'OKC', 'line': 30.5})  # OKC played, he isn't in its box score
    assert pm.grade_doc(doc, ROWS) == 1  # Murray's game isn't in the archive yet
    assert doc['picks'][-1]['res'] == 'void'
    p = doc['picks']
    assert (p[0]['result'], p[0]['res'], p[0]['hrRes']) == (5, 'hit', 'miss')   # over 3.5 hits; over Hard Rock's 5.5 misses
    assert p[1]['res'] == 'hit' and p[2]['res'] == 'push' and p[3]['res'] == 'void' and 'res' not in p[4]


def test_grade_job_folds_and_deletes(monkeypatch):
    """Sheets aren't kept: a fully graded day goes into the pmTally doc and its sheet is deleted."""
    monkeypatch.setattr(pm, 'now_et', lambda: dt.datetime(2026, 12, 1, 0, 31))
    pick = lambda name, team, side='over', grade='A', **k: {'market': 'ast', 'side': side, 'player': name, 'team': team, 'line': 3.5, 'odds': '+117', 'uodds': '-157', 'grade': grade, **k}
    db = FakeDB([{'coll': 'ledger/pm', 'id': '2026-11-30', 'data': {'date': '2026-11-30', 'picks': [
                     pick('G. Allen', 'CHA', hr={'line': 3.5, 'odds': '+120', 'uodds': '-150'}), pick('Mikel Brown Jr.', 'BKN', side='under', grade='C'), pick('J. Murray', 'DEN')]}},
                 {'coll': 'ledger/pm', 'id': '2026-12-01', 'data': {'date': '2026-12-01', 'picks': [pick('G. Allen', 'CHA')]}}],
                tables={'player_games': ROWS})
    assert pm.grade(db) == 2
    kept = db.get('ledger/pm/2026-11-30')
    assert kept and kept['picks'][0]['res'] == 'hit' and db.get('pmTally') is None   # Murray's game isn't final: day stays open, nothing tallied yet
    assert 'res' not in db.get('ledger/pm/2026-12-01')['picks'][0]                     # tonight's sheet isn't graded before its games
    assert pm.grade(db) == 0                                                          # nothing new: not counted twice
    monkeypatch.setattr(pm, 'now_et', lambda: dt.datetime(2026, 12, 3, 2, 31))       # 3 days on: the day closes with Murray ungraded
    pm.grade(db)
    assert db.get('ledger/pm/2026-11-30') is None                                     # sheet deleted
    t = db.get('pmTally')
    assert t['days'] == ['2026-11-30']
    a = t['groups']['all']
    assert (a['w'], a['l']) == (2, 0) and abs(a['u'] - (1.17 + 100 / 157)) < 1e-3     # Allen o3.5 +117 hit, Brown u3.5 -157 hit
    assert (a['hw'], a['hl']) == (1, 0) and abs(a['hu'] - 1.2) < 1e-9                # graded at Hard Rock +120 when it had the prop
    assert t['groups']['side:under']['w'] == 1 and t['groups']['grade:C']['w'] == 1 and t['groups']['mkt:ast']['w'] == 2


def test_fold_never_counts_a_day_twice(monkeypatch):
    monkeypatch.setattr(pm, 'now_et', lambda: dt.datetime(2026, 12, 1, 0, 31))
    t = pm.fold({}, [{'market': 'pts', 'side': 'over', 'res': 'miss', 'odds': '-110', 'grade': 'B'}], '2026-11-30')
    db = FakeDB([{'coll': '', 'id': 'pmTally', 'data': t}, {'coll': 'ledger/pm', 'id': '2026-11-30', 'data': {'date': '2026-11-30', 'picks': []}}])
    pm.grade(db)
    assert db.get('pmTally')['groups']['all']['l'] == 1 and db.get('ledger/pm/2026-11-30') is None
