"""
Uses:
    - Proto-Results by Entry
Creates:
    -Stats by School.xlsx
"""

import pandas as pd
import numpy as np
import utils as util
from config import ROOT, EVENT_LIST
from formatting import write_sheet
from reports.timing import progress

_EVENTS = EVENT_LIST + ['Group', 'PA', 'Interp']


def _calculate_event_group_stats(data: dict, school_name: str):
    data[school_name]['LP'] = (
        data[school_name]['EXT'] +
        data[school_name]['IMP']
        )/2

    data[school_name]['Group'] = (
        data[school_name]['DUO'] +
        data[school_name]['OID']
        )/2

    data[school_name]['PA'] = (
        data[school_name]['OO'] +
        data[school_name]['INF'] +
        data[school_name]['ENT']
        )/3

    data[school_name]['Interp'] = (
        data[school_name]['HI'] +
        data[school_name]['DI'] +
        data[school_name]['POI'] +
        data[school_name]['POE']
        )/4
    return data


def _pooled_ranks(frame: pd.DataFrame, cols: list):
    """Flatten the rank columns into one float array with NaNs dropped."""
    ranks = frame[cols].to_numpy(dtype=float).ravel()
    return ranks[~np.isnan(ranks)]


def _calculate_school_stats(df, champs=False):
    if champs:
        df = df[df['Break'] == 1]  # filter BEFORE grouping
        rank_cols = ['F1', 'F2', 'F3', 'F4', 'F5']
    else:
        rank_cols = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']
    data = {}
    for school_name, df_school in progress(df.groupby('Tm')):
        row = {}
        if not champs:
            row['Class'] = df_school['Class'].iloc[0]
            row['District'] = df_school['District'].iloc[0]
            row['Size'] = len(df_school)
        row['AvgRk'] = 7
        row['SDRk'] = 0
        row.update({event: 7 for event in _EVENTS})

        ranks = _pooled_ranks(df_school, rank_cols)
        if len(ranks) > 0:
            row['AvgRk'] = round(np.mean(ranks), 4)
            row['SDRk'] = round(np.std(ranks), 4)
        for event_name, df_event in df_school.groupby('Event'):
            ranks = _pooled_ranks(df_event, rank_cols)
            if len(ranks) > 0:
                row[event_name] = round(np.mean(ranks), 4)
        data[school_name] = row
        data = _calculate_event_group_stats(data, school_name)
    df_schools = pd.DataFrame(data).transpose().reset_index()
    df_schools.rename({'index': 'Team'}, axis=1, inplace=True)
    return df_schools


def _save_stats_by_school(df_schools, df_schools_champs):
    df_schools = util.add_header_row(df_schools)
    df_schools_champs = util.add_header_row(df_schools_champs)
    with pd.ExcelWriter(ROOT + r'\Code\Stats by School.xlsx', engine='xlsxwriter') as writer:
        write_sheet(writer, df_schools, "Prelims", "school_stats", index=False, header=None)
        write_sheet(writer, df_schools_champs, "Champs", "school_stats", index=False, header=None)


def build_stats_by_school(df):
    df_schools = _calculate_school_stats(df)
    df_schools_champs = _calculate_school_stats(df, champs=True)
    _save_stats_by_school(df_schools, df_schools_champs)
