"""
Takes raw Speechwire results spreadsheets and produces the clean, unified base table for
Results by Entry.xlsx. There are two key phases here: first, each raw results table is flattened so
that one row equals one entry. Second, each flattened table is then processed into a standardized
format (same number of columns, same data formatting within each column, etc.) and concatenated into
one master canonical table. That table is then cleaned and sent back.

Uses:
    - Results (Raw Format).xlsx
Creates:
    - Proto-Results by Entry
"""

import re
import warnings
import pandas as pd
import numpy as np
from parsing import edgecases as edg
from config import YEAR, ROOT, TOURNAMENTS, NAT_QUALS_SHEETS
import utils as util
from reports.timing import progress

warnings.filterwarnings('ignore')

_GROUP_EVENTS = ['DUO', 'OID', 'Duet']
_DIVISIONS = ['Varsity', 'Novice']
_METADATA = ['Tournament', 'Event']

_BLANK_COLS = ['Opps.', 'Opp. Avg', 'S1', 'S2', 'S3', 'CumeS', 'RecipsS', 'CumeST',
               'RecipsST', 'SemiSec', 'SemiRdRk', 'SemiResult', 'CumeT', 'RecipsT',
               'P4', 'P5', 'P6']

_IRRELEVANT_COLS = ['Spkr.', 'Spkr..1', 'Prelim', 'Prelim.1', 'Prelim.2', 'PrelimsC', 'Finals.1',
               '1s', '2s', '3s', '1s.1', '2s.1', '3s.1', 'Playoff',  'Drop B/W',
               'Opp. Avg', 'Opp. Avg..1', 'Opps..1']

# =============================================================================
#### Raw format to flattened form
# =============================================================================

def _has_division_in_prelims(df) -> bool:
    """Checks if first value in the 'Prelims' column is actually a 'Novice'/'Varsity' string"""
    cell = df['Prelims'].to_list()[0]
    if cell in ['Varsity', 'Novice']:
        return True
    return False


def _correct_missing_division_column(df):
    """Inserts or relocates the Division column to index 3 for each event group."""
    frames = []
    for _, df_event in df.groupby('Event', sort=False):
        df_event = df_event.copy()
        cols = df_event.columns.to_list()
        if _has_division_in_prelims(df_event):
            # Shift header names right to insert 'Division' at index 3, dropping the extra tail col
            new_cols = cols[:3] + ['Division'] + cols[3:-3] + ['Tournament', 'Event']
            df_event.columns = new_cols
        else:
            # 3rd-to-last column is an unnamed NaN column; name it 'Division' and move to index 3
            cols[-3] = 'Division'
            df_event.columns = cols
            df_event = util.move_column(df_event, 'Division', 3)
        frames.append(df_event)
    return pd.concat(frames, ignore_index=True)


def _is_division_misaligned(df) -> bool:
    """True if Division holds more than division labels (ranks spilled into it)."""
    return df['Division'].nunique() > 3  # NaN not counted


def _find_shift_positions(df) -> np.ndarray:
    """Positions of Division and every column to its right, skipping Tournament/Event."""
    start = df.columns.get_loc('Division')
    positions = np.arange(start, df.shape[1])
    return positions[~df.columns[positions].isin(_METADATA)]


def _correct_group_event_shift(df) -> pd.DataFrame:
    """Shifts group-event rows one column right from Division onward when Speechwire gave
    those events no Division cell. Works wherever Tournament/Event sit, works with duplicate
    or NaN column names (positional throughout), and is a no-op on an already-fixed table."""
    if not _is_division_misaligned(df):
        return df

    df = df.copy()
    div_pos = df.columns.get_loc('Division')
    positions = _find_shift_positions(df)
    is_cast = False

    for event in _GROUP_EVENTS:
        rows = np.flatnonzero(df['Event'].eq(event))
        if rows.size == 0:
            continue
        first = df.iat[rows[0], div_pos]
        if pd.isna(first) or first in _DIVISIONS:  # already aligned
            continue

        if not is_cast:  # object dtype so rank strings can land in float columns
            for pos in positions:
                df.isetitem(pos, df.iloc[:, pos].astype(object))
            is_cast = True

        block = df.iloc[rows, positions].to_numpy(dtype=object)
        shifted = np.full(block.shape, np.nan, dtype=object)
        shifted[:, 1:] = block[:, :-1]
        df.iloc[rows, positions] = shifted
    return df


def _find_division_header(df, tournament_name):
    """Returns 'first event' or 'other event' if 'Division' appears in an event's table headers."""
    for pos, val in enumerate(df[0]):
        # pos = tournament name header; pos + 1 = event name header; pos + 2 = table headers
        if val == tournament_name and 'Division' in df.iloc[pos + 2].values:
            return 'first event' if pos == 0 else 'other event'
    return None


def _parse_raw_sheet(df, sheet):
    """Converts raw SpeechWire results sheet into a flattened DataFrame."""
    tournament_name = df.iloc[0, 0]
    df = util.drop_speechwire_rows(df)
    division_header = _find_division_header(df, tournament_name)

    df, df_finals, df_semis = edg.split_elim_tables(df, sheet, tournament_name)

    df.columns = df.iloc[2].to_list()
    df['Tournament'] = sheet
    df['Event'] = util.create_event_column_list(df, tournament_name)
    df = util.drop_unneeded_rows(df, tournament_name, mode="results")

    if division_header == 'first event':
        df = _correct_group_event_shift(df)
    elif division_header == 'other event':
        df = _correct_missing_division_column(df)

    df = (
        df
        .pipe(util.move_column, 'Event', 0)
        .pipe(util.move_column, 'Tournament', 0)
        .rename(columns={'Competitor(s)': 'Competitor'})
        .dropna(subset=['Competitor'])
        .drop(columns=['Head to', 'Judges'], errors='ignore')
        .reset_index(drop=True)
    )

    if df_finals is not None:
        df = edg.attach_elim_data(df, df_finals, df_semis)
    return df

# =============================================================================
#### Flattened form to canonical table
# =============================================================================

def _correct_division_in_prelims(df):
    # identify rows that need to be shifted (mask is a Series of Booleans)
    mask = df['Prelims'].isin(['Varsity', 'Novice'])
    # copy division value BEFORE shifting overwrites 'Prelims'
    df.loc[mask, 'Division'] = df.loc[mask, 'Prelims']
    # shift all columns from 'Prelims' onward one spot to the left
    df.loc[mask, 'Prelims':] = df.loc[mask, 'Prelims':].shift(-1, axis=1)
    return df


def _correct_division_column(df) -> pd.DataFrame:
    """Guarantees an aligned Division column: realigns group events whose ranks spilled
    into it, or creates it and pulls division labels out of Prelims."""
    if 'Division' in df.columns:
        return _correct_group_event_shift(df)
    df['Division'] = ''  # appended at the end, same position as before
    if 'Varsity' in df['Prelims'].to_list():
        df = _correct_division_in_prelims(df)
    return df


def _add_blank_columns(df) -> pd.DataFrame:
    """Appends any missing optional columns as blanks."""
    for column in _BLANK_COLS:
        if column not in df.columns:
            df[column] = ''
    return df


def _split_prelim_columns(df, cols, num_ranks):
    """Combines multiple prelim rank columns and splits each digit into P1..P{num_ranks}."""
    combined = pd.Series('', index=df.index)
    for col in cols:
        combined = combined + df[col].fillna('').astype(str)
    combined = combined.str.replace(', ', '', regex=False)
    for i in range(num_ranks):
        df[f'P{i + 1}'] = pd.to_numeric(combined.str[i], errors='coerce').astype('Int64')
    return df.drop(columns=cols)


def _split_two_round_prelims(df):
    if df.dtypes['PrelimsA'].name == 'int64' and df.dtypes['PrelimsB'].name == 'int64':
        #This is a two-round, two-ranks tournament. [Doane, Elkhorn]
        df.rename({'PrelimsA':'P1', 'PrelimsB':'P2'},axis=1,inplace=True)
        df['P3'] = ''
    else:
        df = _split_prelim_columns(df, ['PrelimsA', 'PrelimsB'], num_ranks=3)
    return df


def _clean_ranks_down_to_integers(x):
    if pd.isna(x):
        return x
    if isinstance(x, (int, float)):
        return int(x)
    # Remove speaker points like '(50)' and non-digits, leaving just the ranks ('111')
    return re.sub(r'\(.*?\)|\D', '', str(x))


def _standardize_prelim_columns(df):
    """Renames raw prelim columns into P1-P3 or PrelimsA-C and cleans/splits their rank values."""
    cols = df.columns
    tourn = df['Tournament'].iloc[0]

    # 3 prelim columns ('Unnamed: 7' & '8' with division, or 'Unnamed: 6' & '7' without)
    if 'Unnamed: 8' in cols:
        df = df.rename(columns={'Prelims': 'P1', 'Unnamed: 7': 'P2', 'Unnamed: 8': 'P3'})
    elif 'Unnamed: 6' in cols and 'Unnamed: 7' in cols:
        if tourn in NAT_QUALS_SHEETS:
            df = df.rename(
                columns={'Prelims': 'PrelimsA', 'Unnamed: 6': 'PrelimsB', 'Unnamed: 7': 'PrelimsC'}
            )
        else:
            df = df.rename(columns={'Prelims': 'P1', 'Unnamed: 6': 'P2', 'Unnamed: 7': 'P3'})
    # 2 prelim columns (flighted / 2-round)
    elif 'Unnamed: 7' in cols:
        df = df.rename(columns={'Prelims': 'PrelimsA', 'Unnamed: 7': 'PrelimsB'})
    elif 'Unnamed: 6' in cols:
        df = df.rename(columns={'Prelims': 'PrelimsA', 'Unnamed: 6': 'PrelimsB'})
    else:
        print(tourn)

    if 'P1' in df.columns:
        for col in ['P1', 'P2', 'P3']:
            df[col] = df[col].apply(_clean_ranks_down_to_integers)
    elif 'PrelimsC' in df.columns:
        df = _split_prelim_columns(df, ['PrelimsA', 'PrelimsB', 'PrelimsC'], num_ranks=6)
    elif 'PrelimsA' in df.columns:
        for col in ['PrelimsA', 'PrelimsB']:
            df[col] = df[col].apply(_clean_ranks_down_to_integers)
        df = _split_two_round_prelims(df)

    return df


def _drop_irrelevant_columns(df):  # TODO: move to utils as generalizable drop_columns(df, cols)(?)
    for column in _IRRELEVANT_COLS:
        try:
            df.drop([column],axis=1,inplace=True)
        except KeyError:
            pass
    return df


def _move_columns(df):
    column_dict = {'Div':5, 'P1':6, 'P2':7, 'P3':8, 'CumeP':9, 'RecipsP':10,
            'PrelimResult':11, 'F1':12, 'F2':13, 'F3':14, 'CumeF':15, 'RecipsF':16,
            'FinalRdRk':17, 'FinalResult':18, 'Break':19, 'OppAvgRk':20, 'OppBeat':21,
            'F4':22, 'F5':23, 'S1':24, 'S2':25, 'S3':26,
            'CumeS':27, 'RecipsS':28, 'CumeST':29, 'RecipsST':30, 'SemiSec':31,
            'SemiRdRk':32, 'SemiResult':33, 'CumeT':34, 'RecipsT':35,
            'P4':36, 'P5':37, 'P6':38,
            }
    for column, index in column_dict.items():
        column_to_move = df.pop(column)
        df.insert(loc=index, column=column, value=column_to_move)
    return df


def _rename_to_canonical(df):
    df.rename({'Team':'Tm','Division':'Div',
               'Opp. Avg.':'OppAvgRk','Opps.':'OppBeat'},axis=1,inplace=True)
    if 'All ranks' in df.columns.to_list():
        df.rename({'All ranks':'CumeP','Rank':'CumeF'},axis=1,inplace=True)
    else:
        df.rename({'Rank':'CumeP','Rank.1':'CumeF'},axis=1,inplace=True)
    return df


def _split_finals_ranks(df):
    # For when Results sheet already splits finals ranks into 3 columns
    if 'Unnamed: 13' in df.columns:
        second_col = 'Unnamed: 12' if 'Unnamed: 12' in df.columns else 'Unnamed: 14'
        f2_col, f3_col = sorted([second_col, 'Unnamed: 13'])
        df = df.rename(columns={'Finals': 'F1', f2_col: 'F2', f3_col: 'F3'})
        df['F4'] = np.nan
        df['F5'] = np.nan
        return df

    finals_str = df['Finals'].apply(_clean_ranks_down_to_integers).fillna('').astype(str)
    for i in range(5):
        df[f'F{i + 1}'] = pd.to_numeric(finals_str.str[i].replace('0', np.nan), errors='coerce')

    return df.drop(columns=['Finals'])


def _calculate_recips(x):
    """Returns 1 / int(x), or 0 if x is non-numeric, missing, or zero."""
    try:
        return 1 / int(x)
    except (ValueError, ZeroDivisionError):
        return 0


def _calculate_round_recips(df, rank_cols, source_col, target_col):
    """Renames the source reciprocals column and computes rounded sum of rank reciprocals."""
    df = df.rename(columns={source_col: target_col})
    recips_sum = df[rank_cols].apply(lambda col: col.map(_calculate_recips)).sum(axis=1)
    df[target_col] = recips_sum.round(2)
    return df


def _classify_break(x) -> tuple[int | float, int | str, int]:
    """Returns FinalRdRk, FinalResult, and Break code for a finals placement value."""
    # 1 = Champs, 2 = Honors, 3 = Merit, 4 = Consi
    if pd.isna(x):
        return x, 'PrelimResult', 0
    try:
        final_rd_rk = int(x)
        return final_rd_rk, final_rd_rk, 1
    except ValueError:
        tiers = {'(X)': (6, 2), '(Y)': (12, 3), '(Z)': (18, 4)}
        final_rd_rk = int(str(x)[0])
        for tag, (offset, break_code) in tiers.items():
            if tag in str(x):
                return final_rd_rk, final_rd_rk + offset, break_code
    return final_rd_rk, final_rd_rk, 1


def _split_finals_result(df) -> pd.DataFrame:
    """Classifies Finals.1 strings into FinalRdRk, FinalResult, and Break integer columns."""
    classified = df['Finals.1'].apply(_classify_break)
    df['Finals.1'] = classified

    target_cols = ['FinalRdRk', 'FinalResult', 'Break']
    split_df = pd.DataFrame(classified.tolist(), index=df.index, columns=target_cols)
    df[target_cols] = split_df.apply(pd.to_numeric, errors='coerce').astype('Int64')
    return df


def _calculate_prelim_result(df):
    """Assigns sequential 1-based prelim placement ranks within each Event group."""
    df['PrelimResult'] = df.groupby('Event', sort=False).cumcount() + 1
    return df


def _correct_final_result(df):
    df['FinalResult'] = (
        df['FinalResult']
        .where(df['FinalResult'] != 'PrelimResult', df['PrelimResult'])
    )
    return df

def _add_index_column(df):  # TODO: modular start value option, move into utils?
    """Adds 1-indexed (rather than 0-indexed) INDEX column at position 0"""
    df.insert(0, 'INDEX', range(1, len(df) + 1))
    return df


def _sort_results(df):
    df['Tournament'] = pd.Categorical(df['Tournament'], categories=list(TOURNAMENTS[YEAR]))
    return df.sort_values(
        ['Tournament', 'Event', 'FinalResult'], ascending=[False, True, True], ignore_index=True
    )


def _rename_columns_excel_style(df):
    # Replace NaN or None column names with "Unnamed: #"
    df.columns = [
        f"Unnamed: {i}" if col is None or (isinstance(col, float) and np.isnan(col)) else col
        for i, col in enumerate(df.columns)
    ]
    # Update duplicate column names with a ".1", ".2", etc. appended
    new_columns = pd.Series(df.columns)
    counts = new_columns.groupby(new_columns).cumcount()  # Track counts for each duplicate group
    df.columns = np.where(counts == 0, new_columns, new_columns + '.' + counts.astype(str))
    return df


def _standardize_flattened_results(df, sheet) -> pd.DataFrame:
    """Runs the full standardization and cleanup pipeline on flattened tournament results."""
    return (
        df
        .pipe(_rename_columns_excel_style)
        .pipe(_correct_division_column)  # must run before _add_blank_columns
        .pipe(_add_blank_columns)
        .pipe(_standardize_prelim_columns)
        .pipe(_split_finals_ranks)
        .pipe(_calculate_round_recips, ['P1', 'P2', 'P3'], 'Recips', 'RecipsP')
        .pipe(_calculate_round_recips, ['F1', 'F2', 'F3', 'F4', 'F5'], 'Recips.1', 'RecipsF')
        .pipe(_split_finals_result)
        .pipe(_calculate_prelim_result)
        .pipe(lambda d: edg.correct_lsw_duo_prelims(d) if sheet == 'LSW' else d)
        .pipe(_correct_final_result)
        .pipe(_drop_irrelevant_columns)
        .pipe(_rename_to_canonical)
        .pipe(_move_columns)
    )


def _clean_results(df):
    """Sorts results, adds a 1-indexed index column, and cleans values."""
    return (
        df
        .pipe(_sort_results)
        .pipe(_add_index_column)
        .replace('W', np.nan)
        .apply(util.safe_to_numeric)
        .pipe(lambda d: edg.correct_nat_quals_info_semis(d) if YEAR == '25-26' else d)
    )


def build_results_by_entry():
    file_location = ROOT + r'\Manual\Results (Raw Format).xlsx'
    data = {}
    for sheet in progress(util.get_tournament_list()):
        temp = pd.read_excel(file_location, sheet_name=sheet, header=None)
        temp = _parse_raw_sheet(temp, sheet)
        temp = _standardize_flattened_results(temp, sheet)
        data[sheet] = temp
    df = pd.concat(data.values(), ignore_index=True)
    df = _clean_results(df)
    return df
