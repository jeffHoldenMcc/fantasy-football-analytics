"""Prepare nflverse weekly rows and compare player-specific rolling windows."""
import pandas as pd

POSITIONS = ['QB','RB','WR','TE']
NUMERIC = ['week','fantasy_points_ppr','targets','carries','attempts','passing_tds','rushing_tds','receiving_tds']
FIELDS = ['season','season_type','position','player_id','player_display_name','team','opponent_team'] + NUMERIC

def prepare(raw, cutoff, year=2026):
    missing = set(FIELDS).difference(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    rows = raw.loc[(raw.season == year) & (raw.season_type == 'REG') &
                   raw.position.isin(POSITIONS), FIELDS].copy()
    for field in NUMERIC:
        rows[field] = pd.to_numeric(rows[field], errors='raise')
    if rows[['player_id'] + NUMERIC].isna().any().any():
        raise ValueError('Missing player identifier or required number.')
    rows = rows.loc[rows.week.between(1, cutoff)].sort_values(['player_id','week'])
    if rows.duplicated(['player_id','week']).any():
        raise ValueError('Duplicate player weeks. Review the source before ranking.')
    return rows.rename(columns={'fantasy_points_ppr':'ppr','player_display_name':'player'})

def metrics(rows, window, minimum):
    groups = rows.groupby('player_id')
    out = groups[['player','position','team','week']].last()
    out['games'] = groups.size()
    out['sd'] = groups.ppr.std()
    totals = groups.ppr.sum()
    out["td_share"] = (4*groups.passing_tds.sum()+6*(groups.rushing_tds.sum()+groups.receiving_tds.sum()))/totals.where(totals>0)*100
    recent = groups.tail(window).groupby('player_id')
    for field in ['ppr','targets','carries','attempts']:
        out[field] = groups[field].mean()
        out['recent_'+field] = recent[field].mean()
        out['change_'+field] = out['recent_'+field] - out[field]
    return out.loc[out.games >= max(minimum,window)].copy()
