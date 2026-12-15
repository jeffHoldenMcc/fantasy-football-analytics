"""Fetch and validate each season separately. Never overwrite the demo snapshots."""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from http.client import HTTPException

import pandas as pd
import streamlit as st

from analysis import prepare, POSITIONS, FIELDS

SCHEDULE = 'https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv'
BASE = 'https://github.com/nflverse/nflverse-data/releases/download/stats_player/'
ERRORS = (OSError, HTTPException, ValueError, KeyError, EOFError, TimeoutError)

def url(year):
    return f'{BASE}stats_player_week_{year}.csv'

@st.cache_data(ttl=3600, show_spinner=False)
def schedule():
    with urlopen(SCHEDULE, timeout=15) as response:
        return pd.read_csv(BytesIO(response.read()), low_memory=False,
            usecols=['season','game_type','week','home_team','away_team','home_score','away_score'])

def complete_rows(raw, year, games):
    """Stop at the first week missing a score or either team's player records."""
    if not set(FIELDS).issubset(raw.columns):
        raise ValueError("Missing weekly player columns")
    regular = games[(games.season==year) & (games.game_type=='REG')]
    stats = prepare(raw, None, year, regular)
    end = 0
    for week, slate in regular.groupby('week', sort=True):
        if week != end+1 or slate[['home_score','away_score']].isna().any().any():
            break
        expected = set(zip(slate.home_team, slate.away_team))
        expected |= {(away, home) for home, away in list(expected)}
        actual = stats[stats.week==week]
        if set(zip(actual.team, actual.opponent_team)) != expected:
            break
        end = int(week)
    if not end:
        raise ValueError('No complete regular season weeks available')
    rows = stats.loc[stats.week<=end].copy()
    rows.attrs["audit"]["Beyond last complete week"] = len(stats)-len(rows)
    validate(rows, end)
    return rows

def validate(rows, end):
    expected = set(range(1, end+1))
    if set(rows.week) != expected or set(rows.position) != set(POSITIONS):
        raise ValueError('Incomplete season coverage')
    if rows[['player','team','opponent_team']].isna().any().any():
        raise ValueError('Missing player or team')
    if not rows[rows.position=='RB'].groupby('player_id').size().ge(6).any():
        raise ValueError('Insufficient running back history')

@st.cache_data(ttl=3600, show_spinner=False, max_entries=2)
def download(year):
    with urlopen(url(year), timeout=15) as response:
        raw = pd.read_csv(BytesIO(response.read()), low_memory=False)
    rows = complete_rows(raw, year, schedule())
    return rows, dict(audit=rows.attrs['audit'], source='nflverse', raw=len(raw), fields=len(raw.columns),
                      fetched=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'))

def snapshot(year):
    raw = pd.read_csv(Path(__file__).with_name(f'{year}.csv'))
    raw = raw.rename(columns={'ppr':'fantasy_points_ppr','player':'player_display_name'})
    end = int(pd.to_numeric(raw.week,errors="coerce").where(lambda w:w.between(1,18)).max())
    rows = prepare(raw, end, year)
    validate(rows, end)
    return rows, dict(audit=rows.attrs['audit'], source='Local CSV', raw=None, fields=None, fetched=None)

@st.cache_data(ttl=300, show_spinner=False, max_entries=2)
def load_season(year):
    try:
        rows, info = download(year)
        return rows, info
    except ERRORS as exc:
        try:
            rows, info = snapshot(year)
        except ERRORS as local:
            raise RuntimeError(f'Unable to load {year}. Check the network and restore {year}.csv from the project ZIP.') from local
        info['reason'] = type(exc).__name__
        return rows, info

def refresh():
    schedule.clear()
    download.clear()
    load_season.clear()
