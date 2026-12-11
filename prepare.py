"""Regenerate compact input files from the two downloaded nflverse releases."""
from analysis import prepare
import pandas as pd
from pathlib import Path
import sys
for file, year, cutoff in zip(sys.argv[1:], [2025,2026],[18,13]):
    df = pd.read_csv(file,low_memory=False)
    result=prepare(df,cutoff,year)
    print(year,df.shape,len(result))
    result.to_csv(Path(__file__).with_name(f'{year}.csv'),index=False)
