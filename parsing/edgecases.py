"""
Catch-all for edge cases that clutter the main pipeline. Primarily handling of tournaments with
separate elimination round tables when having semifinals (LSW), five-judge finals (LSW), Duo and 
Duet appearing at the same tournament (LSW), and also a manual update for 25-26 nat quals info semis
"""

import pandas as pd
import numpy as np
from config import YEAR, F_COLS, S_COLS
import utils as util

_BREAKS = {"Final": 1, "Next-in Final": 2, "Merit Final": 3, "Consolation Final": 4, "Semifinal": 5}

_META = ['Code', 'Competitor', 'Team']
_FINALS = ['CumeF','RecipsF','FinalResult', 'Event','Tournament','Break']
_COLS = _META + F_COLS + ['CumeT', 'RecipsT'] + _FINALS
_COLS_B = _META + F_COLS + _FINALS
_COLS_C = _META + F_COLS[:3] + _FINALS
_FSTATS = F_COLS + ['CumeF', 'RecipsF', 'FinalResult', 'CumeT', 'RecipsT']
_SSTATS = S_COLS + ['CumeS', 'RecipsS', 'CumeST', 'RecipsST', 'SemiSec', 'SemiRdRk', 'SemiResult']

_OID_DICT = {
    '24-25': {
        'D135': {'F1': 1, 'F2': 1, 'F3': 1, 'CumeF': 3,'RecipsF': 3,'FinalResult': '1 (X)'},
        'I118': {'F1': 2, 'F2': 2, 'F3': 2, 'CumeF': 6, 'RecipsF': 1.5, 'FinalResult': '2 (X)'},
        'H107': {'F1': 3, 'F2': 3, 'F3': 3, 'CumeF': 9, 'RecipsF': 1, 'FinalResult': '3 (X)'},
        'H102': {'F1': 4, 'F2': 4, 'F3': 4, 'CumeF': 12, 'RecipsF': .75, 'FinalResult': '4 (X)'},
        'Z110': {'F1': 1, 'F2': 3, 'F3': 1, 'CumeF': 5, 'RecipsF': 2.33, 'FinalResult': '1 (Y)'},
        'J105': {'F1': 4, 'F2': 1, 'F3': 2, 'CumeF': 7, 'RecipsF': 1.75, 'FinalResult': '2 (Y)'},
        'AK107':{'F1': 3, 'F2': 2, 'F3': 3, 'CumeF': 8, 'RecipsF': 1.17, 'FinalResult': '3 (Y)'},
        'Z105': {'F1': 2, 'F2': 4, 'F3': 4, 'CumeF': 10, 'RecipsF': 1, 'FinalResult': '4 (Y)'},
    },
    '25-26': {
        'T101': {'F1': 1, 'F2': 2, 'F3': 1, 'CumeF': 4, 'RecipsF': 2.5, 'FinalResult': '1 (X)'},
        'AA109': {'F1': 2, 'F2': 1, 'F3': 2, 'CumeF': 5, 'RecipsF': 2, 'FinalResult': '2 (X)'},
        'SS131': {'F1': 3, 'F2': 4, 'F3': 3, 'CumeF': 10, 'RecipsF': 0.92, 'FinalResult': '3 (X)'},
        'GG101': {'F1': 4, 'F2': 3, 'F3': 4, 'CumeF': 11, 'RecipsF': 0.83, 'FinalResult': '4 (X)'},
    },
}

_INF_DICT = {
    'Moyo Ogun':  # name functions as speaker code
        {'S1':2, 'S2':2, 'S3':2, 'CumeS':6,
         'RecipsST':13, 'SemiSec':'B', 'SemiRdRk':2, 'SemiResult':1},
    'Anoushka Jacob':
        {'S1':3, 'S2':1, 'S3':1, 'CumeS':5,
         'RecipsST':13, 'SemiSec':'A', 'SemiRdRk':1, 'SemiResult':2},
    'Nya Curtis':
        {'S1':1, 'S2':2, 'S3':2, 'CumeS':5,
         'RecipsST':14, 'SemiSec':'A', 'SemiRdRk':2, 'SemiResult':3},
    'Meher Mahl':
        {'S1':4, 'S2':1, 'S3':1, 'CumeS':8,
         'RecipsST':16, 'SemiSec':'B', 'SemiRdRk':1, 'SemiResult':4},
    'Claire Timperley':
        {'S1':1, 'S2':3, 'S3':4, 'CumeS':6,
         'RecipsST':17, 'SemiSec':'B', 'SemiRdRk':3, 'SemiResult':5},
    'Braelyn Bouton':
        {'S1':2, 'S2':3, 'S3':4, 'CumeS':9,
         'RecipsST':18, 'SemiSec':'A', 'SemiRdRk':3, 'SemiResult':6},
    'Brooke Samson':
        {'S1':3, 'S2':4, 'S3':3, 'CumeS':10,
         'RecipsST':21, 'SemiSec':'B', 'SemiRdRk':4, 'SemiResult':7},
    'Ashmiza Shaik':
        {'S1':4, 'S2':4, 'S3':3, 'CumeS':11,
         'RecipsST':22, 'SemiSec':'A', 'SemiRdRk':4, 'SemiResult':8},
}


def _convert_oid_final_result(x) -> str:
    """Formats a 'rank_break' string back into a placement label with section suffix."""
    replacements = {'1': '', '2': ' (X)', '3': ' (Y)', '4': ' (Z)'}
    final_rd_rk, break_value = x.split('_')
    return final_rd_rk + replacements[break_value]


def _parse_finals(df):
    """Parses finals rows by event, standardizes column schemas, and formats OID placements."""
    df = util.drop_headers(df, 'Final round').reset_index(drop=True)
    frames = []

    for _, df_event in df.groupby('Event'):
        df_event = util.drop_event_header(df_event).reset_index(drop=True)

        columns = df_event.iloc[0].to_list()
        columns[-3:] = ['Event', 'Tournament', 'Break']
        df_event.columns = columns

        df_event = util.drop_headers(df_event, columns[0])  # Drop table headers
        df_event = df_event.drop(columns=['Judges'], errors='ignore').dropna(axis=1, how='all')

        col_count = len(df_event.columns)
        if col_count == 16:
            df_event.columns = _COLS
        elif col_count in [14, 12]:  # OID Champs/Honors at LSW
            df_event.columns = _COLS_B if col_count == 14 else _COLS_C
            oid_keys = (
                df_event['FinalResult'].fillna(0).astype(int).astype(str)
                + '_'
                + df_event['Break'].fillna(0).astype(int).astype(str)
            )
            df_event['FinalResult'] = oid_keys.apply(_convert_oid_final_result)

        frames.append(df_event.reindex(columns=_COLS))

    df_finals = pd.concat(frames, ignore_index=True)
    return df_finals.apply(util.safe_to_numeric)


def _parse_semi_sections(df) -> pd.Series:
    """Assigns sequential section letters ('A', 'B', ...) per event based on round headers."""
    is_header = df[0].astype(str).str.endswith(' round')
    sec_nums = is_header.groupby(df['Event']).cumsum()
    return (sec_nums + 64).map(chr)


def _parse_semis(df):
    """Cleans semifinal rows, assigns headers and numeric types, and ranks within each section."""
    df = df.reset_index(drop=True)
    df['SemiSec'] = _parse_semi_sections(df)

    df = df.dropna(axis=1, how='all')
    df = util.drop_headers(df, 'Semifinal round')
    df = util.drop_nan_rows(df, 3)  # Drops semifinalist rows not in that section (and thus NaN)

    columns = df.iloc[0].to_list()
    columns[-4:] = ['Event', 'Tournament', 'Break', 'SemiSec']
    columns[3:6] = ['S1', 'S2', 'S3']
    df.columns = columns

    df = util.drop_headers(df, columns[0])  # Drop table headers
    df = df.rename(
        columns={
            'Name': 'Competitor',
            'All ranks': 'CumeST',
            'All': 'RecipsST',
            'Rank': 'CumeS',
            'Recips': 'RecipsS',
            'Place': 'SemiResult',
        }
    )

    df = df.apply(util.safe_to_numeric)
    df = df.sort_values(
        by=['Event', 'SemiSec', 'CumeS', 'RecipsS'],
        ascending=[True, True, True, False],
        ignore_index=True,
    )
    df['SemiRdRk'] = df.groupby(['Event', 'SemiSec']).cumcount() + 1
    return df


def _parse_break_codes(df):
    """Extracts section round headers from column 0 and maps them to numeric break codes."""
    col0 = df[0].astype(str)
    round_headers = col0.where(col0.str.endswith(' round')).ffill().str.removesuffix(' round')
    df['Break'] = round_headers.map(_BREAKS)
    return round_headers.map(_BREAKS)


def _parse_elims(df, sheet, tournament_name):
    """Cleans raw elimination rows, assigns event and break codes, and splits finals/semis."""
    df = util.drop_headers(df, 'Elimination round results').reset_index(drop=True)
    df['Event'] = util.create_event_column_list(df, tournament_name)
    df['Tournament'] = sheet

    df = util.drop_headers(df, tournament_name)
    df = util.drop_nan_rows(df, 0)
    df['Break'] = _parse_break_codes(df)

    df_finals = _parse_finals(df[df['Break'] == 1].copy())
    df_semis = _parse_semis(df[df['Break'] == 5].copy())
    return df_finals, df_semis


def split_elim_tables(df, sheet, tournament_name) -> pd.DataFrame:  # tuple(pd.DF x3 too long)
    """Splits prelim and elimination sections if an elim header exists, processing elims."""
    if 'Elimination round results' not in df[0].values:
        return df, None, None
    
    idx = df[0].to_list().index('Elimination round results') - 2
    df_prelim = df.iloc[:idx].dropna(axis=1, how='all')
    df_finals, df_semis = _parse_elims(df.iloc[idx:], sheet, tournament_name)
    return df_prelim, df_finals, df_semis


def _correct_oid_results(df) -> pd.DataFrame:
    """Applies manual OID overrides from _OID_DICT[YEAR] by Code + Event"""
    is_oid = df['Event'] == 'OID'
    for code, data in _OID_DICT.get(YEAR, {}):  # TODO: .get not fully implemented yet
        mask = is_oid & (df['Code'] == code)
        for variable, value in data.items():
            df[variable] = df[variable].astype(object)
            df.loc[mask, variable] = value
    return df


def _convert_elims_to_raw_format(df) -> pd.DataFrame:
    """Squashes F1-F5 into a 'Finals' string and restores raw column names, so elim rows pass 
    through canonicalization like any other results."""
    finals_str = df[F_COLS].fillna(0).astype(int).astype(str).agg(', '.join, axis=1)
    df['Finals'] = finals_str.replace('0, 0, 0, 0, 0', np.nan)
    df = df.drop(columns=F_COLS)
    return df.rename(columns={'CumeF': 'Rank', 'RecipsF': 'Recips', 'FinalResult': 'Finals.1'})


def attach_elim_data(df, df_finals, df_semis) -> pd.DataFrame:
    """Merges finals and semifinal results onto prelim rows by Code and Event."""
    for temp in [df, df_finals, df_semis]:
        temp['Event'] = temp['Event'].astype(str).str.upper()  # "INF" was converted to infinity
    df = (
        df
        .merge(df_finals[['Code', 'Event'] + _FSTATS], on=['Code', 'Event'], how='left')
        .merge(df_semis[['Code', 'Event'] + _SSTATS], on=['Code', 'Event'], how='left')
    )
    df = _correct_oid_results(df)
    return _convert_elims_to_raw_format(df)


def correct_lsw_duo_prelims(df) -> pd.DataFrame:
    """Adjusts DUO prelim placements above 24 by subtracting the 24 duet entries."""
    is_duo_over_24 = (df['Event'] == 'DUO') & (df['PrelimResult'] > 24)
    df.loc[is_duo_over_24, 'PrelimResult'] -= 24
    return df


def correct_nat_quals_info_semis(df) -> pd.DataFrame:
    """Overwrites NQ_N INF semi/elim values for competitors listed in _INF_DICT."""
    mask = (df['Tournament'] == 'NQ_N') & (df['Event'] == 'INF') & df['Competitor'].isin(_INF_DICT)
    for competitor, data in _INF_DICT.items():
        competitor_mask = mask & (df['Competitor'] == competitor)
        for column, value in data.items():
            df.loc[competitor_mask, column] = value
    return df
