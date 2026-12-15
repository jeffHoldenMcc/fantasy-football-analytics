"""Regenerate compact input files from the two downloaded nflverse releases."""
from data_source import complete_rows, schedule
import pandas as pd
from pathlib import Path
import sys
games = schedule()
for file, year in zip(sys.argv[1:], [2025,2026]):
    df = pd.read_csv(file,low_memory=False)
    result=complete_rows(df,year,games)
    print(year,df.shape,len(result))
    result.to_csv(Path(__file__).with_name(f'{year}.csv'),index=False)
