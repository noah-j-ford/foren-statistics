"""
Uses:
    - Results by Entry.xlsx
Creates:
    - H2H/All Classes/{event_name}.xlsx
    - H2H/All Classes (Prelims)/{event_name}.xlsx
"""

import copy
from pathlib import Path
import pandas as pd
import numpy as np
from config import EVENT_LIST, ROOT, SAVE_H2H_PRELIM_SHEETS
from config import H2H_COLS, H2H_SHEETS, F_COLS, S_COLS
from formatting import write_sheet
from reports.timing import progress

_BALLOT_COLS = {'Sc1': ['P1'], 'Sc2': ['P2'], 'Sc3': ['P3'], 'ScF': F_COLS, 'ScS': S_COLS}
_PRELIM_SECTIONS = ('Sc1', 'Sc2', 'Sc3')


def _initialize_win_counts(df):
    """Returns zeroed win counts per event, shaped data[event][attacker][defender] = 0."""
    data = {e: {} for e in EVENT_LIST}
    for event_name, df_event in df.groupby('Event'):
        competitors = df_event['Competitor'].unique()  # .unique() retains order, unlike set()
        data[str(event_name)] = {c: dict.fromkeys(competitors, 0) for c in competitors}
    return data


def _calculate_wins_matrix(df, cols):
    """Returns an n x n matrix where [i, j] counts the ballots on which i outranked j."""
    n = len(df)
    wins_matrix = np.zeros((n, n), dtype=int)
    for col in cols:
        ranks = df[col].to_numpy()
        wins_matrix += (ranks[:, None] < ranks[None, :])
    return wins_matrix


def _update_win_counts(data, event_name, competitors, wins_matrix):
    """Adds one section's wins matrix into data[event_name] in place."""
    event_data = data[event_name]
    for i, attacker in enumerate(competitors):
        for j, defender in enumerate(competitors):
            wins = int(wins_matrix[i, j])
            if wins > 0:
                event_data[attacker][defender] += wins


def _update_pairwise_wins(df, data):
    """Tallies every section's ballots into all-rounds and prelims-only win counts."""
    prelim_data = copy.deepcopy(data)
    # TODO: wire in P4/P5/P6
    for (_, event_name), df_event in progress(df.groupby(['Tournament', 'Event'])):
        for section_col, cols in _BALLOT_COLS.items():
            valid_cols = [c for c in cols if c in df_event.columns]
            if not valid_cols:
                continue
            is_prelim = section_col in _PRELIM_SECTIONS
            for _, df_section in df_event.groupby(section_col):
                competitors = df_section['Competitor'].to_list()
                wins_matrix = _calculate_wins_matrix(df_section, valid_cols)
                _update_win_counts(data, event_name, competitors, wins_matrix)
                if is_prelim:
                    _update_win_counts(prelim_data, event_name, competitors, wins_matrix)
    return data, prelim_data


def _calculate_meetings(wins, wins_inv):
    """Returns the total ballots each pair shared (wins plus losses)."""
    return wins + wins_inv


def _calculate_net_wins(wins, wins_inv):
    """Returns each attacker's wins minus losses against each defender."""
    return wins - wins_inv


def _calculate_win_pct(wins, meetings):
    """Returns each attacker's win percentage against each defender, rounded to a whole number."""
    return round((wins / meetings)*100)


def _calculate_h2h_tables(event_wins):
    """Returns the Wins, Meetings, Net, and WinPct matrices for one event's win counts."""
    wins = pd.DataFrame(event_wins).transpose().sort_index().sort_index(axis=1)
    wins_inv = wins.transpose()
    meetings = _calculate_meetings(wins, wins_inv)
    return {
        'Wins': wins,
        'Meetings': meetings,
        'Net': _calculate_net_wins(wins, wins_inv),
        'WinPct': _calculate_win_pct(wins, meetings),
    }


def _add_header_rows(tables):
    """Prepends a row of competitor names to each table, keeping the attacker index."""
    # not util.add_header_row: that resets the index, which holds the attacker names
    header = pd.DataFrame(tables['Wins'].columns).T
    header.columns = tables['Wins'].columns
    return {name: pd.concat([header, table], axis=0) for name, table in tables.items()}


def write_h2h_sheets(writer, tables):
    """Writes the four H2H tables into an open workbook, one formatted sheet each."""
    for sheet in H2H_SHEETS:
        df = tables[sheet].reset_index().rename({'index': 'Attacker ↓'}, axis=1)
        layout = "h2h_winpct" if sheet == 'WinPct' else "h2h_counts"
        write_sheet(writer, df, sheet, layout=layout, index=False, header=None)


def _save_h2h_workbooks(data, prelim_data):
    """Saves one workbook per event to H2H/All Classes and, if enabled, All Classes (Prelims)."""
    outputs = {'All Classes': data}
    if SAVE_H2H_PRELIM_SHEETS:
        outputs['All Classes (Prelims)'] = prelim_data
    for folder, wins in outputs.items():
        directory = Path(ROOT) / 'H2H' / folder
        directory.mkdir(parents=True, exist_ok=True)
        for event_name, event_wins in wins.items():
            tables = _add_header_rows(_calculate_h2h_tables(event_wins))
            with pd.ExcelWriter(directory / f'{event_name}.xlsx', engine='xlsxwriter') as writer:
                write_h2h_sheets(writer, tables)


def build_h2hs(df):
    """Builds every event's h2h workbooks from Results by Entry and saves them"""
    data = _initialize_win_counts(df)
    data, prelim_data = _update_pairwise_wins(df[H2H_COLS], data)
    _save_h2h_workbooks(data, prelim_data)