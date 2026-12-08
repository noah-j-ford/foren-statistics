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


def get_nietoc_bid_level(x):
    scores = [0, 1, 3, 6, 12, 18, 24]
    return scores[bisect_right([5, 11, 21, 51, 61, 71], x)]


def calculate_depth_points(df):
    """
    Depth Points:
        (6-Avg Prelim Rank+1) * Prelim Rounds + 
        (6-Avg Champs Rank+1) * Champs Breaks +
        2(Champs Breaks) + (Honors Breaks)
    """
    cols = ['1s', '2s', '3s', '4s', '5s', '6s', 'AvgChampsPlacement', 'ChampsTotal', 'BreakTotal']
    df[cols] = df[cols].apply(pd.to_numeric, errors='coerce')
    df['Depth Points'] = (
        df['1s']*6 + 
        df['2s']*5 + 
        df['3s']*4 +
        df['4s']*3 + 
        df['5s']*2 + 
        df['6s']*1 +
        round((6-df['AvgChampsPlacement']+1)*df['ChampsTotal']).fillna(0) +  # Champs Points
        df['ChampsTotal']*2 +  # Champs Breaks
        (df['BreakTotal'] - df['ChampsTotal'])  # Honors Breaks
    )
    return df
