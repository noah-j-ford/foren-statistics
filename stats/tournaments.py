"""
Uses:
    - Proto-Results by Entry
Creates:
    - Stats by Tournament.xlsx
"""

import pandas as pd
from config import YEAR, ROOT, EVENT_LIST, TOURNAMENTS
from reports.timing import progress


def get_tournament_stats(df):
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


def create_stats_by_tournament(df):
    df_tournaments = get_tournament_stats(df)
    df_tournaments.to_excel(ROOT + r'\Code\Stats by Tournament.xlsx')
