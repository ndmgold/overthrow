"""Build site/data.json for the Overthrow demo from the combined IPL database.

Usage: python3 -I scripts/build_demo_data.py <ipl_combined.db> site/data.json

Aggregates batting and bowling by player, season, team, phase and opposition type,
plus per-player innings stats, strike rate by length, shot types and shot control.
Super overs are left out; the voided PBKS v DC match (8 May 2025) is not in the database.
"""
import sys, sqlite3, json, pandas as pd, numpy as np
DB, OUT = sys.argv[1], sys.argv[2]
c = sqlite3.connect(DB)
d = pd.read_sql("select * from deliveries where super_over=0", c)
m = pd.read_sql("select match_id, season, team1, team2, date, venue from matches", c)
p = pd.read_sql("select * from players", c)
w = pd.read_sql("select match_id, innings, seq, player_out_id, kind from wickets", c)
mp = pd.read_sql("select match_id, team, player_id from match_players", c)
SEAS = {'2007/08': 2008, '2009/10': 2010, '2020/21': 2020}
m['season'] = m.season.map(lambda s: SEAS[s] if s in SEAS else int(s))
TEAM = {'Delhi Daredevils': 'Delhi Capitals', 'Kings XI Punjab': 'Punjab Kings',
        'Royal Challengers Bangalore': 'Royal Challengers Bengaluru', 'Rising Pune Supergiants': 'Rising Pune Supergiant'}
tn = lambda t: TEAM.get(t, t)
for col in ['team1', 'team2']: m[col] = m[col].map(tn)
d['batting_team'] = d.batting_team.map(tn); mp['team'] = mp.team.map(tn)
d = d.merge(m[['match_id', 'season', 'team1', 'team2']], on='match_id')
d['bowling_team'] = np.where(d.batting_team == d.team1, d.team2, d.team1)
d['phase'] = np.select([d.over < 6, d.over < 15], [0, 1], 2)
btype = p.set_index('player_id').bowling_type.map({'pace bowler': 0, 'spin bowler': 1})
hand = p.set_index('player_id').batting_hand.map({'RHB': 0, 'LHB': 1})
d['btype'] = d.bowler_id.map(btype).fillna(2).astype(int)
d['hand'] = d.batter_id.map(hand).fillna(2).astype(int)
teams = sorted(set(m.team1) | set(m.team2)); ti = {t: i for i, t in enumerate(teams)}
d['bt'] = d.batting_team.map(ti); d['wt'] = d.bowling_team.map(ti)
# wickets onto balls
w = w.merge(d[['match_id', 'innings', 'seq', 'season', 'bt', 'phase', 'btype', 'bowler_id', 'wt', 'hand']], on=['match_id', 'innings', 'seq'])
BOWLW = {'bowled', 'caught', 'caught and bowled', 'lbw', 'stumped', 'hit wicket'}
d['faced'] = (d.wides == 0).astype(int)
d['four'] = ((d.runs_batter == 4) & (d.non_boundary.fillna(0) != 1)).astype(int)
d['six'] = ((d.runs_batter == 6) & (d.non_boundary.fillna(0) != 1)).astype(int)
d['bdot'] = ((d.faced == 1) & (d.runs_batter == 0)).astype(int)
d['legal'] = ((d.wides == 0) & (d.noballs == 0)).astype(int)
d['conc'] = d.runs_total - d.byes - d.legbyes - d.penalty
d['wdot'] = ((d.legal == 1) & (d.runs_total == 0)).astype(int)
outs = w[w.kind != 'retired hurt']
bw = w[w.kind.isin(BOWLW)].copy(); bw['wk'] = 1
d = d.merge(bw[['match_id', 'innings', 'seq', 'wk']], on=['match_id', 'innings', 'seq'], how='left'); d['wk'] = d.wk.fillna(0).astype(int)
# batting rows
bk = ['batter_id', 'season', 'bt', 'phase', 'btype']
bat = d.groupby(bk).agg(r=('runs_batter', 'sum'), b=('faced', 'sum'), f=('four', 'sum'), s=('six', 'sum'), dt=('bdot', 'sum')).reset_index()
o = outs.groupby(['player_out_id', 'season', 'bt', 'phase', 'btype']).size().rename('o').reset_index().rename(columns={'player_out_id': 'batter_id'})
bat = bat.merge(o, on=bk, how='outer').fillna(0)
wk = ['bowler_id', 'season', 'wt', 'phase', 'hand']
bowl = d.groupby(wk).agg(b=('legal', 'sum'), r=('conc', 'sum'), w=('wk', 'sum'), dt=('wdot', 'sum'), f=('four', 'sum'), s=('six', 'sum')).reset_index()
# per match innings stats
pm = d.groupby(['batter_id', 'match_id', 'season', 'bt']).agg(r=('runs_batter', 'sum'), b=('faced', 'sum')).reset_index()
ns = d.groupby(['non_striker_id', 'match_id', 'season', 'bt']).size().reset_index().rename(columns={'non_striker_id': 'batter_id'})[['batter_id', 'match_id', 'season', 'bt']]
pm = pm.merge(ns, on=['batter_id', 'match_id', 'season', 'bt'], how='outer').fillna({'r': 0, 'b': 0})
dis = outs.groupby(['player_out_id', 'match_id']).size().rename('out').reset_index().rename(columns={'player_out_id': 'batter_id'})
pm = pm.merge(dis, on=['batter_id', 'match_id'], how='left').fillna({'out': 0})
bm = d.groupby(['bowler_id', 'match_id', 'season', 'wt']).agg(w=('wk', 'sum'), r=('conc', 'sum'), b=('legal', 'sum')).reset_index()
mp = mp.merge(m[['match_id', 'season']], on='match_id'); mp['t'] = mp.team.map(ti)
mp = mp[mp.match_id.isin(d.match_id.unique()) | True]
# assemble per player-season-team summary: [season, team, matches, bat_inns, notouts, hs, hs_notout, 50s, 100s, bowl_inns, best_w, best_r]
summ = {}
for (pid, s, t), g in mp.groupby(['player_id', 'season', 't']):
    summ[(pid, s, t)] = [int(s), int(t), len(g), 0, 0, 0, 0, 0, 0, 0, 0, 0]
for (pid, s, t), g in pm.groupby(['batter_id', 'season', 'bt']):
    e = summ.setdefault((pid, s, t), [int(s), int(t), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    e[3] = len(g); e[4] = int((g.out == 0).sum())
    top = g.sort_values(['r', 'out'], ascending=[False, True]).iloc[0]
    e[5] = int(top.r); e[6] = int(top.out == 0)
    e[7] = int(((g.r >= 50) & (g.r < 100)).sum()); e[8] = int((g.r >= 100).sum())
for (pid, s, t), g in bm.groupby(['bowler_id', 'season', 'wt']):
    e = summ.setdefault((pid, s, t), [int(s), int(t), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    e[9] = len(g); top = g.sort_values(['w', 'r'], ascending=[False, True]).iloc[0]
    e[10] = int(top.w); e[11] = int(top.r)
# length / control / shots (ball-level data)
LEN = ['YORKER', 'FULL_TOSS', 'FULL', 'GOOD_LENGTH', 'SHORT_OF_A_GOOD_LENGTH', 'SHORT']
dl = d[d.length.isin(LEN)].copy(); dl['li'] = dl.length.map({l: i for i, l in enumerate(LEN)})
lo = outs.merge(d[['match_id', 'innings', 'seq', 'length']], on=['match_id', 'innings', 'seq'])
lo = lo[lo.length.isin(LEN) & (lo.player_out_id == lo.merge(d[['match_id','innings','seq','batter_id']], on=['match_id','innings','seq']).batter_id.values)]
blen = dl.groupby(['batter_id', 'li']).agg(r=('runs_batter', 'sum'), b=('faced', 'sum')).reset_index()
lo['li'] = lo.length.map({l: i for i, l in enumerate(LEN)})
blo = lo.groupby(['player_out_id', 'li']).size()
wlen = dl.groupby(['bowler_id', 'li']).agg(b=('legal', 'sum'), r=('conc', 'sum'), w=('wk', 'sum')).reset_index()
d['ctl'] = d.control.map({'1': 1, '1.0': 1, '0': 0, '0.0': 0})
ctl = d[d.ctl.notna() & (d.season >= 2011)].groupby('batter_id').agg(c=('ctl', 'sum'), n=('ctl', 'count'))
sh = d[d.shot.notna() & (d.shot != '-')].groupby(['batter_id', 'shot']).agg(b=('faced', 'sum'), r=('runs_batter', 'sum'), c=('ctl', 'mean')).reset_index()
# output
active = set(bat.batter_id) | set(bowl.bowler_id)
P = {}
for _, r in p.iterrows():
    if r.player_id not in active: continue
    P[r.player_id] = {'n': r.full_name or r.cricsheet_name, 'k': r.cricsheet_name, 'h': r.batting_hand or '', 'st': r.bowling_style or '',
                      'ty': r.bowling_type or '', 'ci': r.cricinfo_id}
for (pid, s, t), e in summ.items():
    if pid in P: P[pid].setdefault('su', []).append(e)
for pid, g in blen.groupby('batter_id'):
    if pid in P: P[pid]['bl'] = [[int(x.li), int(x.r), int(x.b), int(blo.get((pid, x.li), 0))] for x in g.itertuples()]
for pid, g in wlen.groupby('bowler_id'):
    if pid in P: P[pid]['wl'] = [[int(x.li), int(x.b), int(x.r), int(x.w)] for x in g.itertuples()]
for pid, x in ctl.iterrows():
    if pid in P and x.n >= 30: P[pid]['ct'] = [int(x.c), int(x.n)]
for pid, g in sh.groupby('batter_id'):
    if pid in P:
        g = g.sort_values('b', ascending=False).head(8)
        P[pid]['sh'] = [[x.shot, int(x.b), int(x.r), None if pd.isna(x.c) else round(float(x.c), 3)] for x in g.itertuples()]
for v in P.values():
    v['su'] = sorted(v.get('su', []))
out = {'teams': teams, 'players': P,
       'bat': bat[bk + ['r', 'b', 'o', 'f', 's', 'dt']].astype({'season': int, 'bt': int, 'phase': int, 'btype': int}).values.tolist(),
       'bowl': bowl[wk + ['b', 'r', 'w', 'dt', 'f', 's']].values.tolist(), 'len': LEN,
       'meta': {'matches': int(d.match_id.nunique()), 'balls': int(len(d)), 'seasons': [int(m.season.min()), int(m.season.max())]}}
def clean(x):
    if isinstance(x, list): return [clean(i) for i in x]
    if isinstance(x, dict): return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating, float)): return int(x) if float(x).is_integer() else round(float(x), 3)
    return x
s = json.dumps(clean(out), separators=(',', ':'))
s = s.replace(':NaN', ':null').replace(',NaN', ',null').replace('[NaN', '[null')
open(OUT, 'w').write(s)
print(len(s) / 1e6, 'MB', len(out['bat']), len(out['bowl']), len(P))
