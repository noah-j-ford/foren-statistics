import pandas as pd
from bisect import bisect_right
from standardization import Standardizer
from config import YEAR, TOURNAMENTS, MOST_RECENT_TOURNAMENT, NO_JUDGE_SHEETS
std = Standardizer()


def get_tournament_list(judges=False):
    tournaments = list(TOURNAMENTS[YEAR])
    tournaments = tournaments[:tournaments.index(MOST_RECENT_TOURNAMENT) + 1]
    if judges:
        tournaments = [t for t in tournaments if t not in NO_JUDGE_SHEETS]
    return tournaments


def safe_to_numeric(col):
    """errors='ignore' is deprecated in pandas 3.0, i guess, so this is the equivalent"""
    try:
        return pd.to_numeric(col)
    except (ValueError, TypeError):
        return col


def create_container(columns):
    data = {}
    for c in columns:
        data[c] = []
    return data


def move_column(df, label, index):  # parse_results and parse_sections
    column = df.pop(f'{label}')
    df.insert(index, f'{label}', column)
    return df


def drop_speechwire_rows(df):  # parse_results and parse_sections
    prefixes = ("© 2004-", "This tournament is being run using SpeechWire")
    mask = df[0].astype(str).str.startswith(prefixes)
    return df[~mask].reset_index(drop=True)



def create_event_column_list(df, tournament_name):  # parse_results and parse_sections
    event_column_list, event_name = [[],""]
    for i, row in df.iterrows():
        cell = row[0]
        if cell == tournament_name:
            event_name = std.standardize_event_name(df[0][i+1], keep_novice=True)
        event_column_list.append(event_name)
    return event_column_list


def drop_novice_sections(df):
    return df[~df['Event'].astype(str).str.startswith('N-')]


def drop_unified_speech(df):
    return df[df['Event'] != 'Unified Speech']


def drop_headers(df, first_column_text):
    return df[df.iloc[:, 0] != first_column_text]


def drop_nan_rows(df, column):
    return df[df.iloc[:, column].notna()]


def drop_event_header(df):
    return df[~df.iloc[:, 0].map(std.is_event_name)]


def drop_unneeded_rows(df, tournament_name, mode):  # parse_results and parse_sections
    first_table_header = 'Code' if mode == 'results' else 'Sect.'
    df = drop_novice_sections(df)
    df = drop_unified_speech(df)
    df = drop_headers(df, tournament_name)
    df = drop_headers(df, first_table_header)  #"Code" results, "Sect." sections
    if mode == 'results':
        df = drop_nan_rows(df, 0)
        # don't drop nan's in first column for sections because that would drop 2 finals judges 
        # (first column has "FINAL"-nan-nan)
    df = drop_nan_rows(df, 1)
    df = drop_event_header(df)
    df.reset_index(drop=True, inplace=True)
    return df


def add_header_row(df):
    header = pd.DataFrame([df.columns], columns=df.columns)
    return pd.concat([header, df], ignore_index=True)


def calculate_nietoc_bids(x):
    scores = [0, 1, 3, 6, 12, 18, 24]
    return scores[bisect_right([5, 11, 21, 51, 61, 71], x)]


def evaluate_tournament_toc_score(x):
    if x < 5:
        return 0
    if 5 <= x < 11:
        return 1
    if 11 <= x < 21:
        return 3
    if 21 <= x < 51:
        return 6
    if 51 <= x < 61:
        return 12
    if 61 <= x < 71:
        return 18
    if x >= 71:
        return 24
