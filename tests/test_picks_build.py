from jobs.model import picks_build as P

CAL = {'markets': {'pts': {'a': 0.635, 'b': -0.0707}, 'pass': {'a': 0.8718, 'b': 0.0888}, 'reb': {'a': 0.9766, 'b': -0.0367}}}


def test_nfl_yardage_is_book_only():
    W = P.weights({}, 'nfl')
    assert set(W['off']) == {'pass', 'rush', 'rec'}  # rush/rec projections added nothing to the line (Nov 26 2026)
    assert set(P.weights({}, 'nba')['off']) == {'pts', 'reb', 'ast', 'fg3', 'pra'}  # every NBA market, Dec 15 2026
    for mk in ('pass', 'rush', 'rec'):
        assert P.blend(0.70, 0.52, W, mk) == 0.52  # model ignored, no NFL under shift


def test_book_only_markets_use_learned_book_lean(monkeypatch):
    monkeypatch.setattr(P, 'CAL', {'markets': {'rush': {'ba': 1.0, 'bb': -0.25}, 'reb': {'a': 1.0, 'b': 0.0, 'ba': 1.0, 'bb': -0.5}}})
    nfl, nba = P.weights({}, 'nfl'), P.weights({}, 'nba')
    assert abs(P.book_calibrated(0.50, 'rush', nfl) - 0.4378) < 1e-3   # book 50% -> 44% over: an under lean
    assert P.book_calibrated(0.50, 'rec', nfl) is None                   # not fitted yet: falls back to the plain book price
    assert abs(P.book_calibrated(0.50, 'reb', nba) - 0.3775) < 1e-3   # NBA rebounds are book-only now: their learned lean applies
    assert P.book_calibrated(0.50, 'reb', dict(nba, off=('pts',))) is None  # a market still on the model ignores the book lean
    e = P.evaluate({'market': 'rush', 'line': 60.5, 'odds': '-110', 'uodds': '-110'}, 90.0, nfl)
    assert e['side'] == 'under' and abs(e['pOver'] - P.book_calibrated(0.5, 'rush', nfl)) < 1e-9  # a big model over doesn't matter


def test_book_only_markets_skip_calibration(monkeypatch):
    monkeypatch.setattr(P, 'CAL', CAL)
    nba, nfl = P.weights({}, 'nba'), P.weights({}, 'nfl')
    # NBA points: only the 0.02 under shift, so a book lean of 54% over stays an over pick
    pf = P.calibrated(P.blend(0.40, 0.54, nba, 'pts'), 'pts', nba)
    assert abs(pf - 0.52) < 1e-9 and pf >= 0.5
    assert P.calibrated(0.52, 'pass', nfl) == 0.52
    # a market still on the model keeps its calibration; book-only ones (every NBA market since Dec 15 2026) don't
    assert P.calibrated(0.52, 'reb', dict(nba, off=('pts',))) != 0.52 and P.calibrated(0.52, 'reb', nba) == 0.52


def test_tuned_weights_cannot_drop_off_list():
    W = P.weights({'nfl': {'wModel': 0.15, 'off': []}}, 'nfl')
    assert W['wModel'] == 0.15 and W['off'] == ('pass', 'rush', 'rec')


# ---------- model v7 (Nov 23 2026) ----------
def _nba_comps(v=None, why=None, rr=0.6, mr=34.0):
    c = {'lg': 'nba', 'parts': [{'k': 'pts', 's': 15.0, 'rs': 0.5, 'rr': rr, 'ms': 30.0, 'mr': mr, 'mAdj': 1.1 * 0.97, 'uAdj': 1.12, 'oAdj': 1.04,
                                  'sf': None, 'dF': 1.0, 'a': 1.0, 'b': 0.0}], 'why': why or [], 'opt': None}
    if v: c['v'] = v
    return c


def test_hot_role_not_counted():
    W = P.weights({}, 'nba')
    hot = _nba_comps(v=7, rr=0.6, mr=34.0); flat = _nba_comps(v=7, rr=None, mr=None)
    assert abs(P.project(hot, W) - P.project(flat, W)) < 1e-9          # role up: same as no recent games
    cold = _nba_comps(v=7, rr=0.4, mr=26.0)
    assert P.project(cold, W) < P.project(flat, W)                       # role down still lowers it
    nfl = {'lg': 'nfl', 'v': 7, 'parts': [{'k': 'rush', 's': 60.0, 'r': 90.0, 'sf': None, 'dF': 1.0, 'a': 1.0, 'b': 0.5}], 'opt': None}
    nfl_flat = {**nfl, 'parts': [dict(nfl['parts'][0], r=None)]}
    Wn = P.weights({}, 'nfl')
    assert abs(P.project(nfl, Wn) - P.project(nfl_flat, Wn)) < 1e-9


def test_old_comps_get_v7_boosts():
    W = P.weights({}, 'nba')
    old = _nba_comps(why=['Brown out: +10% min, +12% usage'], rr=None, mr=None)
    m, u, o = P.v7_boosts(old, old['parts'][0])
    assert abs(m - 1.1 * 0.97 / 1.10 * 1.05) < 1e-9 and abs(u - 1.06) < 1e-9 and abs(o - 1.02) < 1e-9
    new = _nba_comps(v=7, why=['Brown out: +5% min, +6% usage'], rr=None, mr=None)
    assert P.v7_boosts(new, new['parts'][0]) == (new['parts'][0]['mAdj'], 1.12, 1.04)  # v7 comps are already v7
    assert P.project(old, W) < 15.0 * 1.1 * 0.97 * 1.12 * 1.04


def test_injury_boost_capped():
    T = {t: {'gp': 15, 'off': {'pts': 115, 'reb': 44, 'ast': 26, 'fg3': 13}, 'def': {'pts': 115, 'reb': 44, 'ast': 26, 'fg3': 13}} for t in ('A', 'B')}
    pool = [{'name': f'Star {i}', 'team': 'A', 'min': 34, 'pts': 25, 'reb': 6, 'ast': 6, 'fg3': 3, 'gpc': 15} for i in range(3)]
    inj = {'players': [{'name': f'Star {i}', 'team': 'A', 'status': 'Out'} for i in range(3)]}
    P_ = {'min': 30, 'pts': 15, 'reb': 5, 'ast': 3, 'fg3': 2, 'gp5': 1}
    ctx = P.nba_context({'player': 'Role Guy', 'team': 'A', 'market': 'pts'}, P_, T, [], 'B', inj, pool, [])
    c = ctx['parts'][0]
    assert ctx['v'] == 7 and c['mAdj'] <= 1.08 + 1e-9 and c['uAdj'] <= 1.08 + 1e-9  # v6 gave +34% min, +15% usage here


def test_projection_scale(monkeypatch):
    W = P.weights({}, 'nba'); p = {'market': 'reb', 'line': 7.5, 'odds': '-110', 'uodds': '-110'}
    monkeypatch.setattr(P, 'CAL', {})
    base = P.evaluate(p, 8.0, W)['pModel']
    monkeypatch.setattr(P, 'CAL', {'markets': {'reb': {'scale': 0.9}}})
    assert P.evaluate(p, 8.0, W)['pModel'] < base
    monkeypatch.setattr(P, 'CAL', {'markets': {'reb': {'scale': 0.5}}})  # capped at -15%
    assert abs(P.evaluate(p, 8.0, W)['pModel'] - P.p_over('reb', 8.0 * 0.85, 7.5)) < 1e-9


def test_nba_totals_paused(tmp_path):
    """NBA total calls follow the book (91-114 through Nov 25 2026); spreads still use the model."""
    import json, datetime as dt
    from jobs.model import gl_build as G
    T = {'Celtics': {'off': {'pace': 100, 'ortg': 125}, 'def': {'drtg': 105}, 'gp': 20}, 'Knicks': {'off': {'pace': 100, 'ortg': 110}, 'def': {'drtg': 118}, 'gp': 20}}
    start = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
    rows = [{'a': 'Celtics', 'h': 'Knicks', 's': start, 'r': '|'.join(['3.5,-110,-110', '200.5,-110,-110', '', '3.5,-105,-115', '200.5,-105,-115'] + [''] * 6)}]
    a = (dt.datetime.now(dt.timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ'); b = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5)).strftime('%Y-%m-%dT%H:%M:%SZ')
    assert G.build(rows, T, a, b, str(tmp_path)) == 1
    c = json.load(open(next(tmp_path.iterdir())))['calls']
    assert c['total']['pm'] > 0.9 and abs(c['total']['pf'] - c['total']['pb']) < 1e-4   # model says big over; ignored
    assert c['total']['paused'] and not c['total']['lean']
    assert abs(c['spread']['pf'] - c['spread']['pb']) > 0.01 and 'paused' not in c['spread']
