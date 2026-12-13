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
_EVENT_GROUPS = {
    'LP': ['EXT', 'IMP'],
    'Group': ['DUO', 'OID'],
    'PA': ['OO', 'INF', 'ENT'],
    'Interp': ['HI', 'DI', 'POI', 'POE'],
}

def _calculate_event_group_averages(row):
    """Returns each event group's average of its events' mean ranks for one school's row."""
    return {
        group: sum(row[event] for event in events) / len(events)
        for group, events in _EVENT_GROUPS.items()
    }


def _combine_ranks(df, cols):
    """Flattens the given rank columns into one float array with NaNs dropped."""
    ranks = df[cols].to_numpy(dtype=float).ravel()
    return ranks[~np.isnan(ranks)]


def _summarize_schools(df, champs=False):
    """Aggregates entries into one row per school of overall and per-event mean ranks."""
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

        ranks = _combine_ranks(df_school, rank_cols)
        if len(ranks) > 0:
            row['AvgRk'] = round(np.mean(ranks), 4)
            row['SDRk'] = round(np.std(ranks), 4)
        for event_name, df_event in df_school.groupby('Event'):
            ranks = _combine_ranks(df_event, rank_cols)
            if len(ranks) > 0:
                row[event_name] = round(np.mean(ranks), 4)
        row.update(_calculate_event_group_averages(row))
        data[school_name] = row
    df_schools = pd.DataFrame(data).transpose().reset_index()
    return df_schools.rename({'index': 'Team'}, axis=1)


def _save_stats_by_school(df_schools, df_schools_champs):
    """Writes the Prelims and Champs school tables to Stats by School.xlsx."""
    df_schools = util.add_header_row(df_schools)
    df_schools_champs = util.add_header_row(df_schools_champs)
    with pd.ExcelWriter(ROOT + r'\Stats by School.xlsx', engine='xlsxwriter') as writer:
        write_sheet(writer, df_schools, "Prelims", "school_stats", index=False, header=None)
        write_sheet(writer, df_schools_champs, "Champs", "school_stats", index=False, header=None)


def build_stats_by_school(df):
    """Builds Stats by School.xlsx (prelims and champs sheets) and saves both tables."""
    df_schools = _summarize_schools(df)
    df_schools_champs = _summarize_schools(df, champs=True)
    _save_stats_by_school(df_schools, df_schools_champs)
