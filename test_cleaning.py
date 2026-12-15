"""Inject isolated defects into a copy of the local player extract."""
import pandas as pd
from test_sources import simulated_release, fixture
from data_source import complete_rows
from analysis import metrics

def test_cleaning():
    raw = pd.read_csv(simulated_release(2026))
    games = fixture()
    original = raw.copy()
    clean = complete_rows(raw,2026,games)
    pd.testing.assert_frame_equal(raw,original)
    key = raw.player_id.value_counts().index[0]
    index = raw.index[raw.player_id==key][-1]
    bad = raw.copy()
    bad.loc[index,['opponent_team','player_display_name']] = None
    bad.loc[index,'team'] = ' '+bad.at[index,'team'].lower()+' '
    bad['carries'] = bad.carries.astype(object)
    bad.loc[index,'carries'] = 'invalid'
    bad.loc[index,'targets'] = -1
    bad.loc[index,'attempts'] = 1.2
    bad.loc[index,'fantasy_points_ppr'] = -2.5
    fixed = complete_rows(bad,2026,games)
    assert len(fixed)==len(clean)
    for field in ['opponent_team','player','team']:
        assert fixed.at[index,field]==clean.at[index,field]
    m = metrics(fixed,3,6).loc[key]
    assert fixed.at[index,'ppr']==-2.5 and pd.notna(m.ppr)
    assert m[['carries','recent_carries','targets','attempts']].isna().all()
    def copies(other):
        return complete_rows(pd.concat([raw,other],ignore_index=True),2026,games)
    assert copies(raw.iloc[[index]]).attrs['audit']['Repeated copy']==1
    assert len(copies(raw.iloc[[index]].assign(carries=float('nan'))))==len(raw)
    conflict = copies(raw.iloc[[index]].assign(carries=99))
    assert len(conflict)==len(raw)-1 and conflict.attrs['review'].count('Conflicting player week')==2
    assert len(copies(raw.iloc[[index]].assign(player_id=' ')))==len(raw)
    print('Cleaning checks passed')

if __name__=='__main__':
    test_cleaning()
