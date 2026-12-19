"""Build the small JSON files the starter pages use, from the repo's own Parquet data.

Usage: python3 -I scripts/build_starter_data.py data site/data

Writes:
  season_races.json  every season's matches in date order, with each player's runs and wickets per match
  team_innings.json  one row per team innings: totals, wickets, balls, opponent, venue, result
Super overs are left out.
"""
import sys, os, json
import pandas as pd

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SEAS = {'2007/08': 2008, '2009/10': 2010, '2020/21': 2020}
TEAM = {'Delhi Daredevils': 'Delhi Capitals', 'Kings XI Punjab': 'Punjab Kings',
        'Royal Challengers Bangalore': 'Royal Challengers Bengaluru', 'Rising Pune Supergiants': 'Rising Pune Supergiant'}

b = pd.read_parquet(f'{SRC}/balls.parquet')
m = pd.read_parquet(f'{SRC}/matches.parquet')
b = b[b.super_over == 0]
m['season'] = m.season.astype(str).map(lambda s: SEAS[s] if s in SEAS else int(s))
for c in ['team1', 'team2', 'winner']:
    m[c] = m[c].map(lambda t: TEAM.get(t, t))
for c in ['batting_team', 'bowling_team']:
    b[c] = b[c].map(lambda t: TEAM.get(t, t))
m = m[m.match_id.isin(b.match_id.unique())].sort_values(['date', 'match_id'])

# season races: runs and wickets per player per match
bat = b.groupby(['match_id', 'batter_id']).batter_runs.sum().reset_index()
bowl = b.groupby(['match_id', 'bowler_id']).bowler_wickets.sum().reset_index()
races = {}
for season, ms in m.groupby('season'):
    ids = ms.match_id.tolist()
    idx = {mid: i for i, mid in enumerate(ids)}
    runs, wkts = {}, {}
    for r in bat[bat.match_id.isin(ids)].itertuples():
        runs.setdefault(r.batter_id, []).append([idx[r.match_id], int(r.batter_runs)])
    for r in bowl[bowl.match_id.isin(ids) & (bowl.bowler_wickets > 0)].itertuples():
        wkts.setdefault(r.bowler_id, []).append([idx[r.match_id], int(r.bowler_wickets)])
    races[int(season)] = {'matches': [[int(x.match_id), str(x.date)[:10], x.team1, x.team2] for x in ms.itertuples()],
                          'runs': runs, 'wickets': wkts}
json.dump(races, open(f'{OUT}/season_races.json', 'w'), separators=(',', ':'))

# team innings totals
inn = b.groupby(['match_id', 'innings', 'batting_team', 'bowling_team']).agg(
    runs=('total_runs', 'sum'), wickets=('wicket', 'sum'), balls=('legal', 'sum')).reset_index()
inn = inn.merge(m[['match_id', 'date', 'season', 'venue', 'winner', 'result']], on='match_id')
rows = [[int(r.match_id), str(r.date)[:10], int(r.season), int(r.innings), r.batting_team, r.bowling_team, r.venue,
         int(r.runs), int(r.wickets), int(r.balls), 'won' if r.winner == r.batting_team else ('lost' if isinstance(r.winner, str) else (r.result or ''))]
        for r in inn.itertuples()]
json.dump({'columns': ['match_id', 'date', 'season', 'innings', 'team', 'opponent', 'venue', 'runs', 'wickets', 'balls', 'result'],
           'rows': rows}, open(f'{OUT}/team_innings.json', 'w'), separators=(',', ':'))
print('season_races.json', os.path.getsize(f'{OUT}/season_races.json'), 'team_innings.json', os.path.getsize(f'{OUT}/team_innings.json'))
