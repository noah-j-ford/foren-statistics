"""
Uses:
    - Proto-Results by Entry
Creates:
    - Stats by Tournament.xlsx
"""

import pandas as pd
from config import YEAR, ROOT, EVENT_LIST, TOURNAMENTS
from reports.timing import progress


def _summarize_tournaments(df):
    """Aggregates entries into one row per tournament of school, competitor, and event counts."""
    data = {}
    for tournament_name, df_tournament in progress(df.groupby('Tournament')):
        event_counts = df_tournament['Event'].value_counts()
        row = {
            'Order': TOURNAMENTS[YEAR].get(tournament_name),
            'Schools': df_tournament['Tm'].nunique(),
            'Competitors': df_tournament['Competitor'].nunique(),
            'Entries': len(df_tournament),
        }  # !!! Add bid calculation (back)
        for event_name in EVENT_LIST:
            row[event_name] = event_counts.get(event_name, 0)
        data[tournament_name] = row
    return pd.DataFrame(data).transpose().sort_values(['Order'])


def build_stats_by_tournament(df):
    """Builds Stats by Tournament.xlsx from Results by Entry and returns the table."""
    df_tournaments = _summarize_tournaments(df)
    df_tournaments.to_excel(ROOT + r'\Stats by Tournament.xlsx')
