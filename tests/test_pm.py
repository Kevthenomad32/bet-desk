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
    assert pm.grade_doc(doc, ROWS) == 1  # Murray's game isn't in the archive yet
    p = doc['picks']
    assert (p[0]['result'], p[0]['res'], p[0]['hrRes']) == (5, 'hit', 'miss')   # over 3.5 hits; over Hard Rock's 5.5 misses
    assert p[1]['res'] == 'hit' and p[2]['res'] == 'push' and p[3]['res'] == 'void' and 'res' not in p[4]


def test_grade_job_closes_days(monkeypatch):
    monkeypatch.setattr(pm, 'now_et', lambda: dt.datetime(2026, 12, 1, 0, 31))
    pick = lambda name, team: {'market': 'ast', 'side': 'over', 'player': name, 'team': team, 'line': 3.5}
    db = FakeDB([{'coll': 'ledger/pm', 'id': '2026-11-30', 'data': {'date': '2026-11-30', 'picks': [pick('G. Allen', 'CHA'), pick('J. Murray', 'DEN')]}},
                 {'coll': 'ledger/pm', 'id': '2026-12-01', 'data': {'date': '2026-12-01', 'picks': [pick('G. Allen', 'CHA')]}}],
                tables={'player_games': ROWS})
    assert pm.grade(db) == 1
    d = db.get('ledger/pm/2026-11-30')
    assert d['picks'][0]['res'] == 'hit' and not d.get('graded')           # Murray still waiting
    assert 'res' not in db.get('ledger/pm/2026-12-01')['picks'][0]           # tonight's sheet isn't graded before its games
    assert pm.grade(db) == 0                                                # nothing new: not counted twice
    monkeypatch.setattr(pm, 'now_et', lambda: dt.datetime(2026, 12, 3, 2, 31))
    pm.grade(db)
    assert db.get('ledger/pm/2026-11-30')['graded']                          # closed after 3 days
