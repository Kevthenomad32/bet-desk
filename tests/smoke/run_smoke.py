"""Browser smoke test: the standalone page boots on the shim, reads seeded data, renders each tab, and writes through the db shim.

    python3 tests/smoke/run_smoke.py BACKUP.json
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, 'web')
backup = json.load(open(sys.argv[1]))
call = lambda side, line, price, pw, lean, res=None: {'side': side, 'line': line, 'price': price, 'pWin': pw, 'pb': 0.5, 'lean': lean, 'anchor': 'Pinnacle', **({'result': res} if res else {})}
backup['docs'] += [
    {'coll': '', 'id': 'cbbBoard', 'data': {'updated': '2026-11-03T14:31:00Z', 'date': '2026-11-03', 'unmatched': 2, 'games': [
        {'away': 'Duke', 'home': 'Kansas', 'start': '2026-11-04T00:30:00Z', 'neutral': True, 'proj': {'margin': 2.1, 'total': 151.4, 'gp': 1},
         'calls': {'spread': call('home', -1.5, -110, 0.531, True), 'total': {**call('under', 152.5, -108, 0.512, False), 'paused': True}}}]}},
    {'coll': 'ledger/cbbgl', 'id': 'cbb-2026-11-03-x-at-y', 'data': {'calls': {'spread': call('away', 3.5, -110, 0.54, True, 'won')}}}]
backup['docs'] += [{'coll': '', 'id': 'softSpots', 'data': {'week': 10, 'updated': 'Nov 11', 'sourceUrl': 'https://propsmadness.com/nfl/props/cheat-sheet', 'games': [
    {'away': 'Chargers', 'home': 'Ravens', 'start': os.environ.get('SOFT_START', '2099-01-01T01:15:00Z'), 'time': 'Mon 8:15 PM ET', 'sides': [
        {'off': 'Ravens', 'def': 'Chargers', 'ranks': [[32, 'TDs allowed to WR', 'WR'], [32, 'Rush attempts allowed to RB', 'RB']], 'targets': [['Derrick Henry', 'RB', 'Rush att', 32]]},
        {'off': 'Chargers', 'def': 'Ravens', 'ranks': [[28, 'Rush TDs allowed to RB', 'RB']]}]}]}}]
backup['docs'] += [{'coll': '', 'id': 'value', 'data': {'updated': '2026-11-03T20:00:00Z', 'rows': [
    {'lg': 'nba', 'game': 'Celtics @ Knicks', 'start': '2099-01-01T00:30:00Z', 'kind': 'prop', 'label': 'Jalen Brunson over 26.5 points', 'price': '+105', 'fair': -100, 'fairP': 0.5, 'ev': 0.025, 'avg': 27.1},
    {'lg': 'cbb', 'game': 'Duke @ Kansas', 'start': '2099-01-01T00:30:00Z', 'kind': 'spread', 'label': 'Kansas -1.5', 'price': '+100', 'fair': -104, 'fairP': 0.51, 'ev': 0.02}]}}]
# price check: tonight's board (Hard Rock line + Pinnacle + best US book)
backup['docs'] += [{'coll': '', 'id': 'nbaOdds', 'data': {'updated': '2026-11-03T20:00:00Z', 'source': 'TheRundown: Hard Rock + Pinnacle',
    'games': [{'away': 'Celtics', 'home': 'Knicks', 'start': '2099-01-01T00:30:00Z', 'book': 'Hard Rock', 'awayMascot': 'Celtics', 'homeMascot': 'Knicks',
               'spread': {'home': -3.5, 'homeOdds': '-110', 'awayOdds': '-110', 'pinHome': -3.5, 'pinHomeOdds': '-104', 'pinAwayOdds': '-106'},
               'total': {'line': 221.5, 'overOdds': '-110', 'underOdds': '-110', 'pinLine': 221.5, 'pinOver': '-103', 'pinUnder': '-107'}, 'ml': {'home': '-150', 'away': '+130', 'pinHome': '-145', 'pinAway': '+135'}}],
    'props': [{'player': 'Jalen Brunson', 'team': 'Knicks', 'market': 'pts', 'line': 26.5, 'odds': '-125', 'uodds': '-105', 'book': 'Hard Rock (FL)', 'pinO': '-108', 'pinU': '-112',
               'bestO': '-110', 'bestU': '+100', 'bestOBook': 'DraftKings', 'bestUBook': 'FanDuel'}]}}]
# PropsMadness: a graded past sheet (record) and a sheet Claude "reads" from an upload (tonight)
backup['docs'] += [{'coll': '', 'id': 'pmTally', 'data': {'days': ['2026-11-29'], 'updated': '2026-11-30T05:31:00Z', 'groups': {
    'all': {'w': 1, 'l': 1, 'p': 0, 'v': 0, 'u': -0.115, 'hw': 0, 'hl': 1, 'hu': -1.0},
    'side:over': {'w': 1, 'l': 0, 'p': 0, 'v': 0, 'u': 0.885, 'hw': 0, 'hl': 0, 'hu': 0}, 'side:under': {'w': 0, 'l': 1, 'p': 0, 'v': 0, 'u': -1.0, 'hw': 0, 'hl': 1, 'hu': -1.0},
    'mkt:pts': {'w': 1, 'l': 0, 'p': 0, 'v': 0, 'u': 0.885, 'hw': 0, 'hl': 0, 'hu': 0}, 'mkt:reb': {'w': 0, 'l': 1, 'p': 0, 'v': 0, 'u': -1.0, 'hw': 0, 'hl': 1, 'hu': -1.0},
    'grade:A': {'w': 1, 'l': 0, 'p': 0, 'v': 0, 'u': 0.885, 'hw': 0, 'hl': 0, 'hu': 0}, 'grade:F': {'w': 0, 'l': 1, 'p': 0, 'v': 0, 'u': -1.0, 'hw': 0, 'hl': 1, 'hu': -1.0}}}}]
PM_SHEET = {'date': None, 'stat': 'points', 'picks': [
    {'side': 'over', 'player': 'J. Brunson', 'pos': 'G', 'team': 'NYK', 'opp': 'BOS', 'home': True, 'grade': 'A', 'line': 26.5, 'odds': '-113', 'uodds': '-114', 'last5': '4/5', 'avg': 28.1,
     'ranks': [['DEF RTG', 26], ['DEF POS', 30], ['PAINT PTS', 24]]},
    {'side': 'under', 'player': 'N. Ament', 'pos': 'F', 'team': 'MIL', 'opp': 'SAS', 'home': True, 'grade': 'D-', 'line': 7.5, 'odds': '-125', 'uodds': '-106', 'last5': '1/5', 'avg': 3.8,
     'ranks': [['DEF RTG', 3], ['DEF POS', 1], ['PAINT PTS', 6]]}]}
ESPN_SB = {'events': [{'id': '401', 'date': '2026-10-29T23:30:00Z', 'season': {'year': 2027, 'type': 2},
                       'status': {'type': {'state': 'in', 'name': 'STATUS_IN_PROGRESS', 'shortDetail': 'Q3 5:12'}},
                       'competitions': [{'broadcasts': [{'names': ['ESPN']}], 'competitors': [
                           {'homeAway': 'home', 'score': '77', 'team': {'abbreviation': 'GS', 'shortDisplayName': 'Warriors'}, 'records': [{'summary': '3-2'}]},
                           {'homeAway': 'away', 'score': '80', 'team': {'abbreviation': 'NY', 'shortDisplayName': 'Knicks'}, 'records': [{'summary': '4-1'}]}]}]}]}
ESPN_SUM = {'header': {'competitions': [{'status': {'type': {'state': 'in'}}, 'competitors': [
                {'homeAway': 'home', 'score': '77', 'team': {'abbreviation': 'GS'}, 'linescores': [{'displayValue': '25'}, {'displayValue': '30'}, {'displayValue': '22'}]},
                {'homeAway': 'away', 'score': '80', 'team': {'abbreviation': 'NY'}, 'linescores': [{'displayValue': '28'}, {'displayValue': '27'}, {'displayValue': '25'}]}]}]},
            'boxscore': {'players': [
                {'team': {'abbreviation': 'GS'}, 'statistics': [{'keys': ['minutes', 'points', 'threePointFieldGoalsMade-threePointFieldGoalsAttempted', 'rebounds', 'assists'],
                                                                'athletes': [{'athlete': {'id': '1', 'displayName': 'Stephen Curry'}, 'starter': True, 'stats': ['30', '25', '5-11', '4', '6']},
                                                                             {'athlete': {'id': '2', 'displayName': 'Bench Guy'}, 'didNotPlay': True, 'stats': []}]}]},
                {'team': {'abbreviation': 'NY'}, 'statistics': [{'keys': ['minutes', 'points', 'threePointFieldGoalsMade-threePointFieldGoalsAttempted', 'rebounds', 'assists'],
                                                                'athletes': [{'athlete': {'id': '3', 'displayName': 'Jalen Brunson'}, 'starter': True, 'stats': ['31', '28', '3-7', '3', '7']}]}]}]}}
PG = [{'league': 'nba', 'game_id': f'g{i}', 'player_id': '99', 'name': 'Darius Garland', 'name_norm': 'darius garland', 'team': 'Cavaliers', 'team_ab': 'CLE',
       'opp': 'Wizards', 'opp_ab': 'WAS', 'date': f'2026-10-2{i}', 'season': 2027, 'starter': True, 'dnp': False, 'stats': {'pts': 20 + i, 'reb': 3, 'ast': 7, 'fg3': 2, 'min': 33}}
      for i in range(1, 6)]

import datetime as _dt
_today = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=5)).date().isoformat()
backup['docs'].append({'coll': 'ledger/bets', 'id': 'gn1', 'data': {'label': 'Jalen Brunson o24.5 pts, Stephen Curry u27.5 pts, Brunson double-double, Knicks ML, Warriors +3.5', 'legs': 3, 'type': 'Parlay',
                       'stake': 20, 'odds': 400, 'status': 'open', 'date': _today, 'sport': 'NBA', 'book': 'Hard Rock Bet'}})
PG += [{'league': 'nba', 'game_id': 'x1', 'player_id': '3', 'name': 'Jalen Brunson', 'name_norm': 'jalen brunson', 'team': 'Knicks', 'team_ab': 'NYK', 'opp': 'Warriors', 'opp_ab': 'GSW',
        'date': '2026-10-30', 'season': 2027, 'starter': True, 'dnp': False, 'stats': {'pts': 30}},
       {'league': 'nba', 'game_id': 'x1', 'player_id': '1', 'name': 'Stephen Curry', 'name_norm': 'stephen curry', 'team': 'Warriors', 'team_ab': 'GSW', 'opp': 'Knicks', 'opp_ab': 'NYK',
        'date': '2026-10-30', 'season': 2027, 'starter': True, 'dnp': False, 'stats': {'pts': 30}}]
errors, logs = [], []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1200, 'height': 900})
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}') if m.type in ('error', 'warning') else None)

    asked = []

    def route(r):
        u = r.request.url
        if 'supabase-js' in u:
            seed = 'window.__SEED=' + json.dumps(backup['docs']) + ';window.__PLAYER_GAMES=' + json.dumps(PG) + ';\n'
            return r.fulfill(body=seed + open(os.path.join(ROOT, 'tests/smoke/mock_supabase.js')).read(), content_type='application/javascript')
        if u.endswith('/config.js'):
            return r.fulfill(body="window.BD_CONFIG={supabaseUrl:'https://test.supabase.co',supabaseAnonKey:'anon'};", content_type='application/javascript')
        if '/functions/v1/claude' in u:
            body = json.loads(r.request.post_data); asked.append(body)
            if 'PropsMadness' in body.get('prompt', ''):
                return r.fulfill(body=json.dumps({'result': PM_SHEET}), content_type='application/json')
            if body.get('mode') == 'chat':
                return r.fulfill(body=json.dumps({'reply': 'This week you are **2–3**.\n\n| Bet | Result |\n|---|---|\n| Trae o9.5 ast | lost |'}), content_type='application/json')
        if '/functions/v1/espn' in u:
            return r.fulfill(body=json.dumps(ESPN_SUM if 'summary' in u else ESPN_SB), content_type='application/json')
        if u.startswith('http://app.test/'):
            path = os.path.join(WEB, u.split('http://app.test/')[1].split('?')[0] or 'index.html')
            if os.path.exists(path):
                return r.fulfill(path=path)
            return r.fulfill(status=404, body='')
        if 'fonts.g' in u:
            return r.fulfill(body='', content_type='text/css')
        return r.fulfill(status=404, body='')
    pg.route('**/*', route)
    pg.goto('http://app.test/index.html')
    pg.wait_for_timeout(2500)
    res = {}
    res['sync'] = pg.inner_text('#sync')
    res['offline_hidden'] = pg.eval_on_selector('#offline', 'e=>e.hidden')
    res['tiles'] = pg.inner_text('#tiles').replace('\n', ' | ')[:300]
    res['week_opts'] = pg.eval_on_selector_all('#tilesWeek option', 'os=>os.map(o=>o.textContent)')[:4]
    pg.select_option('#tilesWeek', index=2); pg.wait_for_timeout(300)
    res['week_tiles'] = pg.inner_text('#tilesTitle') + ' :: ' + pg.inner_text('#tiles').replace('\n', ' | ')[:300]
    res['week_list_all'] = pg.eval_on_selector_all('#betList .bet', 'els=>els.length')
    pg.select_option('#tilesWeek', 'all'); pg.wait_for_timeout(300)
    res['bets_listed'] = pg.eval_on_selector_all('#betList .bet', 'els=>els.length')
    # write path: change the unit setting
    res['bankroll'] = pg.inner_text('#bankPanel').replace('\n', ' | ')[:900]
    pg.screenshot(path=os.environ.get('BANK_SHOT', '/tmp/bank.png'), clip=pg.eval_on_selector('#bankPanel', 'e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y+scrollY,width:r.width,height:r.height}}'), full_page=True)
    pg.click('#bankEdit summary'); pg.fill('#st-unit', '50'); pg.fill('#st-floor', '1700'); pg.click('#st-save'); pg.wait_for_timeout(500)
    res['wrote_settings'] = pg.evaluate("window.__WRITES.some(w=>w.id==='settings'&&w.data.unit===50&&w.data.floor===1700&&w.data.week)")
    # price check in the bet form
    pg.click('#addBetBtn'); pg.fill('#bf-label', 'Brunson o26.5 pts'); pg.fill('#bf-odds', '-125'); pg.wait_for_timeout(900)
    res['pc_prop'] = pg.inner_text('#bdPriceCheck').replace('\n', ' | ')
    pg.fill('#bf-label', 'Jalen Brunson u26.5 points'); pg.fill('#bf-odds', '+100'); pg.wait_for_timeout(900)
    res['pc_under'] = pg.inner_text('#bdPriceCheck').replace('\n', ' | ')
    pg.fill('#bf-label', 'Celtics +3.5'); pg.fill('#bf-odds', '-110'); pg.wait_for_timeout(900)
    res['pc_spread'] = pg.inner_text('#bdPriceCheck').replace('\n', ' | ')
    pg.fill('#bf-label', 'Brunson o1.5 longest rebound'); pg.wait_for_timeout(900)
    res['pc_skip'] = pg.inner_text('#bdPriceCheck').replace('\n', ' | ')
    pg.fill('#bf-label', 'Brunson o26.5 pts, Hart o9.5 reb'); pg.wait_for_timeout(900)
    res['pc_parlay_hidden'] = pg.eval_on_selector('#bdPriceCheck', 'e=>e.hidden')
    if os.environ.get('PCSHOT'):
        pg.fill('#bf-label', 'Brunson o26.5 pts'); pg.fill('#bf-odds', '-125'); pg.wait_for_timeout(900); pg.set_viewport_size({'width': 390, 'height': 844})
        pg.eval_on_selector('#bdPriceCheck', 'e=>e.scrollIntoView({block:"center"})'); pg.wait_for_timeout(200); pg.screenshot(path=os.environ['PCSHOT']); pg.set_viewport_size({'width': 1200, 'height': 900})
    pg.click('#t-nba'); pg.wait_for_timeout(1500)
    pg.wait_for_timeout(800); res['nba_value_gone'] = pg.query_selector('#tab-nba .bd-value') is None
    res['nba_order'] = pg.evaluate("[...document.querySelectorAll('#tab-nba > .panel')].slice(0,3).map(p=>p.id||p.className)")
    res['pm_empty'] = pg.inner_text('#tab-nba .bd-pm').replace('\n', ' | ')[:400]
    pg.set_input_files('#tab-nba .bd-pm-file', files=[{'name': 'points.png', 'mimeType': 'image/png', 'buffer': b'\x89PNG fake'}]); pg.wait_for_timeout(1500)
    res['pm_tonight'] = pg.inner_text('#tab-nba .bd-pm').replace('\n', ' | ')[:900]
    res['pm_saved'] = pg.evaluate("window.__WRITES.filter(w=>w.coll==='ledger/pm').map(w=>w.data.picks.map(p=>p.player+':'+p.market+':'+p.side+':'+(p.hr?p.hr.line:'-')).join(','))")
    res['pm_sent_tokens'] = [a.get('max_tokens') for a in asked if 'PropsMadness' in a.get('prompt', '')]
    if os.environ.get('PMSHOT'):
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.eval_on_selector('#tab-nba .bd-pm', 'e=>e.scrollIntoView()'); pg.wait_for_timeout(200)
        pg.screenshot(path=os.environ['PMSHOT'], full_page=False); pg.set_viewport_size({'width': 1200, 'height': 900})
    res['sixty_tiles'] = pg.inner_text('#sixtyTiles').replace('\n', ' | ')[:200]
    res['ngl_src'] = pg.inner_text('#nglSrc')
    pg.click('#t-nfl'); pg.wait_for_timeout(800)
    res['nfl_title'] = pg.inner_text('#slateTitle')
    pg.wait_for_timeout(1200); res['nfl60'] = pg.inner_text('#tab-nfl .bd-sixty')[:700].replace('\n', ' | ')
    res['soft_spots'] = pg.eval_on_selector_all('#ssDef .ss-g', 'els=>els.length')
    res['soft_title'] = pg.inner_text('#ssTitle')
    res['soft_targets'] = pg.eval_on_selector('#ssDef', 'e=>e.textContent.slice(-160)')
    res['soft_hidden'] = pg.evaluate("document.getElementById('softSpots').hidden")
    pg.click('#t-score'); pg.wait_for_timeout(1500)
    res['scores'] = pg.inner_text('#sbGames').replace('\n', ' | ')[:200]
    pg.click('#sbGames .sb'); pg.wait_for_timeout(1200)
    res['box'] = pg.inner_text('#sbGames .box').replace('\n', ' | ')[:200] if pg.query_selector('#sbGames .box') else None
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.click('#gnBtn'); pg.wait_for_timeout(2500)
    res['gamenight'] = pg.inner_text('#bdGN').replace('\n', ' | ')[:700]
    if os.environ.get('GNSHOT'): pg.screenshot(path=os.environ['GNSHOT'])
    pg.set_viewport_size({'width': 1200, 'height': 900}); pg.click('#bdGN [data-a=x]'); res['gn_closed'] = pg.query_selector('#bdGN') is None
    pg.click('#t-cfb'); pg.wait_for_timeout(800)
    res['cfb60'] = pg.inner_text('#tab-cfb .bd-sixty')[:500].replace('\n', ' | ')
    res['cfb_msg'] = pg.inner_text('#cfbMsg')
    pg.click('#t-tracker'); pg.wait_for_timeout(500)
    pg.click('#t-nba'); pg.wait_for_timeout(300)
    res['ask_gone'] = pg.evaluate("document.querySelector('.bd-ask') === null")
    pg.click('#bdChatBtn'); pg.fill('#bdChat textarea', 'How am I doing this week?'); pg.click('#bdChat form button'); pg.wait_for_timeout(600)
    res['chat'] = pg.inner_text('#bdChat .log').replace('\n', ' | ')[-200:]
    res['chat_sent'] = [a.get('mode') for a in asked], asked[-1]['messages'][-1] if asked else None
    if os.environ.get('CHATSHOT'): pg.set_viewport_size({'width': 390, 'height': 800}); pg.wait_for_timeout(300); pg.screenshot(path=os.environ['CHATSHOT'])
    pg.click('#bdChat [data-a=close]')
    res['chat_btn_back'] = pg.is_visible('#bdChatBtn')
    pg.click('#t-cbb'); pg.wait_for_timeout(800)
    pg.click('#tab-cbb .bd-sx-bar button[data-b="0.53"]'); pg.wait_for_timeout(500)
    res['cbb_order'] = pg.evaluate("[...document.querySelectorAll('#tab-cbb > .panel')].map(p=>p.id||p.className)")
    res['cbb60'] = pg.inner_text('#tab-cbb .bd-sixty')[:500].replace('\n', ' | ')
    res['cbb'] = pg.inner_text('#cbbPanel')[:600].replace('\n', ' | ')
    pg.click('#t-tracker'); pg.wait_for_timeout(300)
    res['export_button'] = pg.evaluate("!!document.getElementById('bdExport') && document.getElementById('bdExport').nextElementSibling.id==='refreshAll'")
    pg.screenshot(path=os.environ.get('SHOT', '/tmp/smoke.png'), full_page=False)
    b.close()
for k, v in res.items():
    print(f'{k}: {v}')
print('page errors:', errors or 'none')
print('console errors:', [l for l in logs if 'Failed to load resource' not in l] or 'none')
sys.exit(1 if errors else 0)
