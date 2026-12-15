"""Offline regression checks for per-season downloads, caching, and fallback."""
from io import BytesIO
from unittest.mock import patch
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest
import data_source as ds

def simulated_release(year):
    rows,_ = ds.snapshot(year)
    raw = rows.rename(columns={'ppr':'fantasy_points_ppr','player':'player_display_name'})
    return BytesIO(raw.to_csv(index=False).encode())

def fixture():
    games=[]
    for year in (2025,2026):
        rows,_=ds.snapshot(year)
        for week,a,b in set(zip(rows.week, rows.team, rows.opponent_team)):
            if a < b:
                games.append([year,'REG',week,a,b,14,7])
    return pd.DataFrame(games,columns=['season','game_type','week','home_team','away_team','home_score','away_score'])

def check():
    games=fixture()
    raw=pd.read_csv(simulated_release(2026))
    last=int(raw.week.max())
    assert ds.complete_rows(raw,2026,games).week.max()==last
    incomplete=games.copy()
    idx=games[(games.season==2026)&(games.week==last)].index[0]
    incomplete.loc[idx,'away_score']=None
    assert ds.complete_rows(raw,2026,incomplete).week.max()==last-1
    missing=raw[~((raw.week==last)&(raw.team==games.loc[idx,'away_team']))]
    assert ds.complete_rows(missing,2026,games).week.max()==last-1
    with patch.object(ds,'schedule',return_value=games):
        check_sources()

def check_sources():
    ds.refresh()
    with patch.object(ds, 'urlopen', side_effect=[simulated_release(2025), TimeoutError()]) as get:
        for _ in range(2):
            assert ds.load_season(2025)[1]['source']=='nflverse'
            assert ds.load_season(2026)[1]['source']=='Local CSV'
        assert get.call_count==2
        assert get.call_args_list[0].args[0].endswith('stats_player_week_2025.csv')
        assert get.call_args_list[1].args[0].endswith('stats_player_week_2026.csv')
    ds.refresh()
    with patch.object(ds,'urlopen',side_effect=[BytesIO(b'bad,input\n1,2'),simulated_release(2026)]):
        assert ds.load_season(2025)[1]['source']=='Local CSV'
        assert ds.load_season(2026)[1]['source']=='nflverse'
    ds.refresh()
    with patch.object(ds,'urlopen',side_effect=OSError('offline')) as get:
        app=AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=60).run()
        assert not app.exception and not app.error
        assert sum('Using 20' in item.value for item in app.warning)==2
        app.run()
        assert get.call_count==2
        get.side_effect=[simulated_release(2025),simulated_release(2026)]
        app.sidebar.button[0].click().run()
        assert get.call_count==4 and not app.exception
        assert not any('Using 20' in item.value for item in app.warning)
    ds.refresh()
    print('Cache, mixed sources, malformed CSV, offline mode and refresh passed')

if __name__=='__main__':
    check()
