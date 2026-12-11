"""Fetch and validate each season separately. Never overwrite the demo snapshots."""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from http.client import HTTPException

import pandas as pd
import streamlit as st

from analysis import prepare, POSITIONS

CUTOFF = {2025: 18, 2026: 13}
BASE = 'https://github.com/nflverse/nflverse-data/releases/download/stats_player/'
ERRORS = (OSError, HTTPException, ValueError, KeyError, EOFError, TimeoutError)

def url(year):
    return f'{BASE}stats_player_week_{year}.csv'

def validate(rows, year):
    expected = set(range(1, CUTOFF[year]+1))
    if set(rows.week) != expected or set(rows.position) != set(POSITIONS):
        raise ValueError('Incomplete season coverage')
    if rows[['player','team','opponent_team']].isna().any().any():
        raise ValueError('Missing player or team')
    if not rows[rows.position=='RB'].groupby('player_id').size().ge(9).any():
        raise ValueError('Insufficient running back history')

@st.cache_data(ttl=86400, show_spinner=False, max_entries=2)
def download(year):
    with urlopen(url(year), timeout=15) as response:
        raw = pd.read_csv(BytesIO(response.read()), low_memory=False)
    rows = prepare(raw, CUTOFF[year], year)
    validate(rows, year)
    return rows, dict(source='nflverse', raw=len(raw), fields=len(raw.columns),
                      fetched=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'))

def snapshot(year):
    raw = pd.read_csv(Path(__file__).with_name(f'{year}.csv'))
    raw = raw.rename(columns={'ppr':'fantasy_points_ppr','player':'player_display_name'})
    rows = prepare(raw, CUTOFF[year], year)
    validate(rows, year)
    return rows, dict(source='Local CSV', raw=None, fields=None, fetched=None)

@st.cache_data(ttl=300, show_spinner=False, max_entries=2)
def load_season(year):
    try:
        return download(year)
    except ERRORS as exc:
        try:
            rows, info = snapshot(year)
        except ERRORS as local:
            raise RuntimeError(f'Unable to load {year}. Check the network and restore {year}.csv from the project ZIP.') from local
        info['reason'] = type(exc).__name__
        return rows, info

def refresh():
    download.clear()
    load_season.clear()
