# Kev's Bet Desk — standalone

Your Bet Desk running on your own accounts instead of inside Claude. Same page, same model (v7), same tracker. It works on your Mac and iPad, and the hourly jobs run in the cloud.

| Piece | Runs on | Cost |
|---|---|---|
| The app (web page) | GitHub Pages | free |
| Your data (bets, picks, model logs) + sign-in | Supabase | free tier |
| Hourly jobs (lines, model, settling, recap) | GitHub Actions | free (public repo) |
| Slip reading, settling odd parlays | Claude API (your Anthropic key) | pay per use, a few $/month |
| Odds | SportsGameOdds (your key) | free tier, 2,500 events/month |
| Scores, box scores, injuries | ESPN's public feeds | free |
| Phone alerts (optional) | ntfy app | free |

Setup takes about 20 minutes. Do the steps in order.

---

## 1. Put the code on GitHub

Create an empty **public** repository named `bet-desk` (no README). Public keeps GitHub Pages and Actions minutes free; nothing private is in the code. Never add your backup file (`bet-desk-backup.json`) to it. Then push this folder to it (or have Claude push it for you).

## 2. Create a Supabase project

Sign up at supabase.com → **New project** (name `bet-desk`, region East US, any strong database password; you won't need it again).
Then make an access token: your avatar → **Account preferences → Access Tokens → Generate new token**. Copy it.

## 3. Add the keys to GitHub (the only copying you do)

Repo **Settings → Secrets and variables → Actions → New repository secret**, one per row:

| Secret | Value |
|---|---|
| `SUPABASE_ACCESS_TOKEN` | the Supabase access token from step 2 |
| `APP_EMAIL` | the email you'll sign in to the app with |
| `APP_PASSWORD` | the password you'll sign in to the app with |
| `SGO_API_KEY` | your SportsGameOdds key |
| `ANTHROPIC_API_KEY` | your key from console.anthropic.com (slip reading, settling odd parlays) |
| `GH_TOKEN` | optional, for the app's Refresh button: github.com → Settings → Developer settings → Fine-grained tokens → only the `bet-desk` repo, **Actions: Read and write** |
| `NTFY_TOPIC` | optional phone alerts: a long random name like `kev-betdesk-7f3k29`; subscribe to it in the **ntfy** app |
| `SUPABASE_PROJECT_REF` | only if your Supabase account has more than one project (the id in the project's URL) |

The project URL and Supabase keys are looked up automatically from the access token; you never copy them.

Optional **Variables** (same page, Variables tab): `CLAUDE_MODEL` (defaults to `claude-sonnet-5-5`), `BETDESK_PICKS_N` (`0` = best-bet locking paused, like now; `3` turns the top 3 back on).

## 4. Turn on Pages, then run setup

1. Repo **Settings → Pages → Build and deployment → Source: GitHub Actions**.
2. **Actions → Set up Supabase → Run workflow.** In about two minutes it creates the database, your app login (with public sign-ups turned off), the three server functions and their keys, then publishes the app and starts loading this season's games (10–15 minutes).

Your app is at `https://your-github-username.github.io/bet-desk/`. If you add or change a key later, just run **Set up Supabase** again; it's safe to repeat.

## 5. Automatic runs

The **Bet Desk jobs** workflow runs by itself every hour at :31 and does what's due on the Eastern clock:

| When (ET) | Job |
|---|---|
| Every hour 8am–10pm | Pre-game: refresh lines + injuries for games in the next hour, log every prop the model prices |
| Every hour 10am–11pm | NBA spreads & totals locks |
| 9:31am daily | Injuries, NBA team stats / players / slate / lines |
| 9:31am Wed | NFL defense, schedule, players, lines (Thu/Sun/Mon: lines refresh) |
| 9:31am Fri, Sat | College football lines |
| 12:31am and 2:31am | Settle your bets, grade picks and logged props |
| 4:31am | Closing lines (CLV) + SportsGameOdds usage |
| 9:31am Mon | Weekly recap (last Monday–Sunday) |
| Sundays hourly 11am–11pm | Live progress on open bets, "one leg away" alert |

You can run any job by hand: **Actions → Bet Desk jobs → Run workflow** (`backfill` reloads the season).

## 6. Bring your history over

1. Open `https://your-github-username.github.io/bet-desk/import.html`, sign in, pick `bet-desk-backup.json`, tap **Import**.
2. Open the app. Your bets, record, profit chart, the model's logged props (60%+ Tracker), NBA game-line calls and model weights are all there.

## Model calibration

Every night the settle job compares what the model said (its raw over chance) with what actually happened on every graded prop, per market, and stores a correction in the `calibration` doc (recent nights count more; a market needs 60 graded props before it gets one). The hourly model runs and the app both apply it, so a model that keeps over-projecting gets pulled back automatically. Since model v7 it also learns a per-market projection scale (actual results ÷ projected averages on v7's own graded props, shrunk toward 1 and capped at ±15%) once a market has 60 of them. Run it by hand with job `calibrate`.

**Book-only markets.** Where the model's projection hasn't beaten the line, the app uses the book's no-vig price instead: every NBA prop market (points; rebounds, assists, threes and PRA since Dec 15 2026, when the model's 55%+ calls had lost 10–22% in each since v7) and NFL passing, rushing and receiving yards (rushing and receiving were added Nov 26 2026, after 1,011 graded props showed overs hitting 39–48% wherever the projection sat against the line). Each of these markets gets its own lean, fitted nightly on the book's price itself (`ba`/`bb` in the `calibration` doc, after 60 graded props, pulled firmly toward no change). The model's numbers are still logged, so a market can be switched back on once it earns it.

**NBA totals are paused** (Nov 26 2026: the model's total calls went 91–114). They follow the book's price, never count as a lean, and stay out of the 60%+ tracker. Spreads are unchanged. **College basketball totals are paused** the same way (Nov 30 2026: total leans went 26–37 the week of Nov 23 and trail for the season); CBB spreads are unchanged.

**NBA game-line grading.** The 12:31am/2:31am settle job grades locked NBA spread and total calls from the archived final scores (the page still grades them too when the NBA tab is open).

**PropsMadness NBA cheat sheets.** On the NBA tab, **Add today's sheets** takes the day's board screenshots (points, rebounds, assists, threes: top 5 best matchups = over, worst = under). Claude reads them into `ledger/pm/<date>`, with Hard Rock's line and Pinnacle's price at upload time. The panel shows tonight's picks against the current Hard Rock price and Pinnacle's fair price, and the settle job grades every pick overnight (`jobs/pm.py`), at the sheet's line and at Hard Rock's. Sheets aren't kept: once a night is graded its results go into one running record (the `pmTally` doc: W-L and units overall, by side, stat and grade) and the sheet is deleted. The sheet is **not in the model**: it gets a say only if its record beats the line over about 150 graded picks.

**Price check.** Typing a single into the Add bet form compares your odds with Pinnacle's no-vig fair price at the same line and names the best price at DraftKings, FanDuel, BetMGM or Caesars when it beats yours.

## TheRundown (optional, Starter plan)

Add a `THERUNDOWN_API_KEY` secret and every line pull (daily, pre-game, college) switches to TheRundown: Hard Rock's own lines and prices, Pinnacle's price at the same line as the model's sharp anchor (`pinO`/`pinU`), and the best price across DraftKings, FanDuel, BetMGM and Caesars (`bestO`/`bestU`). SportsGameOdds stays as the automatic fallback.

## Men's college basketball (needs TheRundown)

November to April the jobs archive every Division I score from ESPN (last season too, on the first run), fit team ratings each morning (points model with home court, opponent-adjusted, last season as the starting point), and price the day's Hard Rock spreads and totals with Pinnacle as the anchor. Calls lock an hour before tip and are graded overnight. See the **CBB** tab.

## SportsGameOdds budget

Odds pulls check the month's usage first: daily line refreshes and closing lines pause at 90%, college lines at 80%, and pre-game refreshes keep running until 98%. Code-update runs never pull odds.

## Your data

Tracker → **Data & tasks status** → **Download my data** saves everything (bets, picks, the model's graded props, settings, weights) as one file. It's your backup (the import page reads it) and what to send Claude when you want the model checked or refit.

## 7. iPad / iPhone

Open the app in Safari → **Share → Add to Home Screen**. It opens full screen like an app and stays signed in.

---

## Running both versions for now

- The two versions don't share data. The import copies everything up to the moment of the export; bets you log afterwards only exist in the app you logged them in. Log new bets in one place.
- **SportsGameOdds usage doubles while both run their jobs** (the free tier is 2,500 events a month). Keep the overlap short, or pause the Claude scheduled tasks that pull odds. The status card shows usage.
- When you're ready to switch: ask Claude for a fresh export of Bet Desk, import it here again (same documents are replaced, nothing duplicates), then turn off the Claude scheduled tasks.

## What's different from the Claude version

- **Lines and prices** are SportsGameOdds consensus, not Hard Rock (FL) specifically, and there's no Pinnacle anchor or "best price elsewhere" (those came from Optimal).
- **College football** shows lines only. Its model ran on Optimal's projections, so there's no CFB model record here.
- **Stats come from ESPN box scores** the app archives itself, instead of StatMuse. Team ratings and pace are computed from those box scores, so numbers can differ slightly from StatMuse's.
- **Injury reports** come from ESPN (in practice more up to date than StatMuse). Your same-day overrides still work the same way.
- A player who hasn't played this season isn't in the injured-teammate pool (StatMuse let the old task borrow last season's numbers).
- **Game logs** in the player popup are this season only, and team ATS records aren't shown on game cards.
- The **weekly recap** is written from a template instead of by Claude.
- GitHub can start scheduled runs a few minutes late. GitHub also pauses scheduled workflows in a repo with no activity for 60 days; it emails you, and one click on **Enable workflow** turns it back on.

## Updating the app later

The page is built from the Claude version by `tools/build_page.py`:

```
python3 tools/build_page.py tools/source_artifact.html web/index.html
```

If the Claude Bet Desk page changes and you want those changes here, save its HTML over `tools/source_artifact.html` and rerun. If a patch no longer fits, the script stops and names it.

## Files

- `web/` — the app (`index.html` is the Bet Desk page; `shim.js` connects it to Supabase, ESPN and Claude; `import.html` restores a backup)
- `supabase/schema.sql` — database tables and security rules (applied by the Set up Supabase workflow)
- `tools/sb_env.sh` — looks up the project URL and keys from the access token
- `supabase/functions/` — `espn` (scores/box scores), `claude` (slip reading), `jobs` (Refresh button)
- `jobs/` — the scheduled jobs (`run.py` decides what's due; `model/` holds the v7 picks model, the NBA game-line model and the closing-line script, unchanged)
- `tests/` — `pytest tests/` for the jobs; `tests/smoke/run_smoke.py` loads the page in a headless browser against a fake database

## Value finder, closing line value, alerts

- **Value finder** (NFL and CBB tabs; on the NBA tab the PropsMadness section takes its place, and NBA value alerts still go out): every Hard Rock price that beats Pinnacle's no-vig fair price at the same line, rebuilt at the end of every hourly run (`jobs/value.py`, the `value` doc). It doesn't use the model.
- **Closing line value**: each hour the last line before every game is saved (`closeSnap`). Once a game starts, your single prop bets get `closeLine`, `clv` (points beaten) and `clvProb` (% edge vs Pinnacle's closing fair price). The Tracker's "Beat the closing line" tile sums it up.
- **Phone alerts** (ntfy, needs the `NTFY_TOPIC` secret): best bets locked, one leg away, the Monday recap, and Hard Rock prices 5%+ better than fair within 4 hours of the game.
- **Grading** reads more slip wording: "20+ points", double-doubles, triple-doubles, rush attempts, pass TDs, completions, rush + rec yards. Anything it can't read still goes to Claude.
- **Ideas and bugs**: open a GitHub Issue (templates included) and they get worked through at check-ins.
