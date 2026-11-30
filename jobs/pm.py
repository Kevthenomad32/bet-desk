"""PropsMadness NBA cheat sheets: Kev uploads the day's boards (points, rebounds, assists, threes; top 5 best and worst
matchups each) in the app, which reads them with Claude into ledger/pm/<date>. The settle job grades every pick here
from the archived box scores, so the app can show whether the sheet beats the line before it gets any say in the model.

A pick: {market: pts|reb|ast|fg3, side: over|under (best matchups = over, worst = under), grade, player ('G. Allen'),
team ('CHA'), opp, line, odds, uodds (the sheet's prices), last5 ('3/5'), avg, ranks: [[label, n], ...] (#1 tough .. #30 soft),
hr: {line, odds, uodds, pinO, pinU} (Hard Rock and Pinnacle when the sheet was uploaded, if the app matched the prop)}.
Graded fields: result (the stat), res (hit | miss | push | void = didn't play), and hrRes (graded at Hard Rock's line)."""
import datetime as dt

from .common import fix_ab, norm, now_et
from .legs import stat_value

MARKETS = ('pts', 'reb', 'ast', 'fg3')


def find(rows, name, team=None):
    """Box-score row for a sheet name ('G. Allen', 'S. Gilgeous-Alexander', 'Mikel Brown Jr.') on that team."""
    ab = fix_ab('nba', (team or '').upper())
    pool = [r for r in rows if r.get('team_ab') == ab] or rows
    n = norm(name.replace('.', ' '))
    hit = [r for r in pool if r['name_norm'] == n]
    if not hit and n:
        w = n.split(); last, first = w[-1], (w[0] if len(w) > 1 else '')
        hit = [r for r in pool if r['name_norm'].split()[-1:] == [last] and (not first or r['name_norm'].startswith(first[0]))]
        if not hit:  # hyphenated or multi-word last names: 'gilgeous alexander'
            tail = ' '.join(w[1:]) if len(w) > 1 else n
            hit = [r for r in pool if r['name_norm'].endswith(tail) and (not first or r['name_norm'].startswith(first[0]))]
    return hit[0] if len({r['player_id'] for r in hit}) == 1 else None


def result_of(side, line, v):
    if v is None:
        return None
    line = float(line)
    return 'push' if v == line else ('hit' if (side == 'over') == (v > line) else 'miss')


def grade_doc(doc, rows):
    """Fill in results for one day's picks from that day's box-score rows. Returns how many picks are still waiting."""
    waiting = 0
    for p in doc.get('picks') or []:
        if p.get('res'):
            continue
        r = find(rows, p.get('player', ''), p.get('team'))
        if r is None:
            waiting += 1
            continue
        if r.get('dnp'):
            p.update(res='void', result=None)
            continue
        v = stat_value(r.get('stats'), p['market'])
        p['result'] = v
        p['res'] = result_of(p['side'], p['line'], v) or 'void'
        hr = p.get('hr') or {}
        if hr.get('line') is not None and v is not None:
            p['hrRes'] = result_of(p['side'], hr['line'], v)
    return waiting


def grade(db):
    """Grade ledger/pm days whose games are over (from yesterday back). A day closes once every pick is graded, or after 3 days."""
    today = now_et().date(); n = 0
    for d in db.list('ledger/pm'):
        day = d.get('date') or d['_id']
        if d.get('graded') or day >= today.isoformat():
            continue
        rows = db.select('player_games', league='eq.nba', date=f'eq.{day}', select='player_id,name,name_norm,team_ab,dnp,stats')
        doc = {k: v for k, v in d.items() if k != '_id'}
        before = sum(1 for p in doc.get('picks') or [] if p.get('res'))
        waiting = grade_doc(doc, rows)
        if not waiting or dt.date.fromisoformat(day) <= today - dt.timedelta(days=3):
            doc['graded'] = True
        db.set(f"ledger/pm/{d['_id']}", doc)
        n += sum(1 for p in doc.get('picks') or [] if p.get('res')) - before
    return n
