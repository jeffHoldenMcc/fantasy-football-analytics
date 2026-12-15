"""Prepare nflverse weekly rows and compare player-specific rolling windows."""
import pandas as pd

POSITIONS = ['QB','RB','WR','TE']
NUMERIC = ['week','fantasy_points_ppr','targets','carries','attempts','passing_tds','rushing_tds','receiving_tds']
FIELDS = ['season','season_type','position','player_id','player_display_name','team','opponent_team'] + NUMERIC

COUNTS = NUMERIC[2:]
KEY = ['player_id','week']

def prepare(raw, cutoff, year=2026, games=None):
    """Work on a copy. Keep a row-level audit of exclusions and unresolved values."""
    missing = set(FIELDS).difference(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    rows = raw[FIELDS].reset_index(drop=True).copy()
    audit = {'input':len(rows), 'variables':len(raw.columns), 'any_na':int(raw.isna().any(axis=1).sum())}
    for col in ['season_type','position','team','opponent_team','player_id','player_display_name']:
        clean = rows[col].astype('string').str.strip()
        if col not in ['player_display_name','player_id']:
            clean = clean.str.upper()
        rows[col] = clean.mask(clean.str.upper().isin(['','NA','N/A','NULL','NONE','*','**','-']))
    rows['season'] = pd.to_numeric(rows.season, errors='coerce')
    rows = rows.loc[rows.season.eq(year) & rows.season_type.eq('REG') &
                    rows.position.isin(POSITIONS)].copy()
    audit['scope'] = len(rows)
    for col in NUMERIC:
        v = pd.to_numeric(rows[col],errors='coerce').astype(float)
        v = v.replace([float('inf'),float('-inf')],float('nan'))
        if col != 'fantasy_points_ppr':
            v = v.where(v.ge(0) & v.mod(1).eq(0))
        rows[col] = v
    issues = []
    def exclude(mask, reason):
        nonlocal rows
        audit[reason] = int(mask.sum())
        if mask.any():
            original = raw.iloc[rows.index[mask]][FIELDS].copy()
            original.insert(0,'reason',reason)
            issues.append(original)
            rows = rows.loc[~mask].copy()

    exclude(rows.week.isna() | ~rows.week.between(1,18) | rows.player_id.isna(),
            'Invalid week or missing player ID')
    rows['week'] = rows.week.astype(int)
    if cutoff is not None:
        exclude(rows.week.gt(cutoff),'Outside week range')
    # A team's only scheduled opponent is a verifiable replacement for a blank.
    audit['opponents'] = 0
    if games is not None:
        home = games[['week','home_team','away_team']].rename(
            columns={'home_team':'team','away_team':'rival'})
        away = home.rename(columns={'team':'rival','rival':'team'})
        lookup = pd.concat([home,away],ignore_index=True).drop_duplicates()
        lookup = lookup.drop_duplicates(['week','team'],keep=False)
        joined = rows.reset_index().merge(lookup, on=['week','team'], how='left',
                                          validate='many_to_one').set_index('index')
        rows = joined.drop(columns='rival')
        audit['opponents'] = int((rows.opponent_team.isna() & joined.rival.notna()).sum())
        rows['opponent_team'] = rows.opponent_team.fillna(joined.rival)
        exclude(joined.rival.isna() | rows.opponent_team.ne(joined.rival).fillna(True),
                'Unverified matchup')
    exclude(rows.team.isna() | rows.opponent_team.isna(),'Missing team or opponent')
    # Use another name only when all known labels for this ID agree.
    names = rows.groupby('player_id').player_display_name
    known = names.transform('first').where(names.transform('nunique').eq(1))
    audit['names'] = int(rows.player_display_name.isna().sum())
    rows['player_display_name'] = rows.player_display_name.fillna(known).fillna(rows.player_id)
    exclude(rows.duplicated(subset=FIELDS), 'Repeated copy')
    # Collapse complementary copies only when all observed values agree.
    duplicate = rows.duplicated(KEY,keep=False)
    if duplicate.any():
        other = [c for c in FIELDS if c not in KEY]
        groups = rows.loc[duplicate].groupby(KEY)[other]
        conflict = groups.transform('nunique').gt(1).any(axis=1)
        exclude(conflict.reindex(rows.index,fill_value=False),'Conflicting player week')
        rows[other] = rows[other].fillna(rows.groupby(KEY)[other].transform('first'))
        exclude(rows.duplicated(KEY),'Merged duplicate')
    audit['unknown'] = {k:int(v) for k,v in rows[NUMERIC[1:]].isna().sum().items()}
    rows = rows.sort_values(KEY).rename(columns={'fantasy_points_ppr':'ppr','player_display_name':'player'})
    rows.attrs['audit'] = audit
    rows.attrs['review'] = pd.concat(issues).to_csv(index=False) if issues else ''
    return rows

def metrics(rows, window, minimum):
    groups = rows.groupby('player_id')
    out = groups[['player','position','team','week']].last()
    out['games'] = groups.size()
    out['sd'] = groups.ppr.std().where(groups.ppr.count().eq(out.games))
    totals = groups.ppr.sum()
    scored = groups[['ppr','passing_tds','rushing_tds','receiving_tds']].count().eq(out.games,axis=0).all(axis=1)
    out['td_share'] = (4*groups.passing_tds.sum()+6*(groups.rushing_tds.sum()+groups.receiving_tds.sum()))/totals.where(scored & totals.gt(0))*100
    recent = groups.tail(window).groupby('player_id')
    for field in ['ppr','targets','carries','attempts']:
        out[field] = groups[field].mean().where(groups[field].count().eq(out.games))
        out['recent_'+field] = recent[field].mean().where(recent[field].count().eq(window))
        out['change_'+field] = out['recent_'+field] - out[field]
    return out.loc[out.games >= max(minimum,window)].copy()
