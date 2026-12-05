"""
Uses:
    - Results by Entry.xlsx
Creates:
    - H2H/All Classes/{event_name}.xlsx
    - H2H/All Classes (Prelims)/{event_name}.xlsx
    - H2H/Class A/{event_name}.xlsx
"""

import copy
import pandas as pd
import numpy as np
from config import EVENT_LIST, ROOT, NO_OID_FLAG, SAVE_H2H_PRELIM_SHEETS
from formatting import write_sheet
from reports.timing import progress
    

def collect_data(df):
    """
    Initializes `data`, a 3-level pairwise win-tracking dictionary for all events and competitors.
    `data[event][attacker][defender] = wins` 
    """
    data = {e: {} for e in EVENT_LIST}
    for event_name, df_event in df.groupby('Event'):
        competitors = df_event['Competitor'].unique()  # .unique() retains order, unlike set()
        data[str(event_name)] = {
            competitor: dict.fromkeys(competitors, 0) for competitor in competitors
        }  # maps every defender key to 0 (starting value) for every attacker
    return data


def calculate_wins_matrix(df, competitors, cols):
    n = len(competitors)  # size of round
    wins_matrix = np.zeros((n, n), dtype=int)  # blank n x n matrix of 0s
    # Tally wins one judge ballot at a time
    for col in cols:
        ranks = df[col].to_numpy()
        # Compare each competitor's rank (column) against every other rank (row)
        # wins are evaluated as True (e.g., 2 < 6; 2 < 5) and therefore add to wins
        wins_matrix += (ranks[:, None] < ranks[None, :])
    return wins_matrix


def update_win_counts(event_name, competitors, is_prelim, wins_matrix, data, prelim_data):
    for i, attacker in enumerate(competitors):
        for j, defender in enumerate(competitors):
            wins = int(wins_matrix[i, j])
            if wins > 0:
                data[event_name][attacker][defender] += wins
                if is_prelim:
                    prelim_data[event_name][attacker][defender] += wins
    return data, prelim_data


def run_pairwise_comparisons(df, data):
    prelim_data = copy.deepcopy(data) 
    # .copy() only copies the outer layer of a dict; .deepcopy() makes a copy of all nested dicts.
    ballot_data = {'Sc1':['P1'], 'Sc2':['P2'], 'Sc3':['P3'],
                   'ScF':['F1','F2','F3','F4','F5'], 'ScS':['S1','S2','S3']}
    for (tournament_name, event_name), df_event in progress(df.groupby(['Tournament', 'Event'])):
        for section_name, cols in ballot_data.items():
            valid_cols = [c for c in cols if c in df_event.columns]
            if not valid_cols:
                # Skip if none of the ballot columns exist in this event
                continue
            is_prelim = True if section_name in ['Sc1', 'Sc2', 'Sc3'] else False
            for section, df_section in df_event.groupby(section_name):
                competitors = df_section['Competitor'].to_list()  # flat competitor name list
                wins_matrix = calculate_wins_matrix(df_section, competitors, valid_cols)
                data, prelim_data = update_win_counts(event_name, competitors, is_prelim, 
                                                      wins_matrix, data, prelim_data)
    return data, prelim_data


def calculate_meetings(wins, wins_inv):
    return wins + wins_inv


def calculate_net_wins(wins, wins_inv):
    return wins - wins_inv


def calculate_win_pct(wins, meetings):
    return round((wins / meetings)*100)


def calculate_h2h_data_sheets(event_name, section_choice, data, prelim_data):
    data_sheets = {}
    if section_choice == 'All':
        data_sheets['Wins'] = pd.DataFrame(
            data[event_name]).transpose().sort_index().sort_index(axis=1)
    else:
        data_sheets['Wins'] = pd.DataFrame(
            prelim_data[event_name]).transpose().sort_index().sort_index(axis=1)
    wins_inv = data_sheets['Wins'].transpose()
    data_sheets['Meetings'] = calculate_meetings(data_sheets['Wins'], wins_inv)
    data_sheets['Net'] = calculate_net_wins(data_sheets['Wins'], wins_inv)
    data_sheets['WinPct'] = calculate_win_pct(data_sheets['Wins'], data_sheets['Meetings'])
    return data_sheets


def add_headers(data_sheets):
    header = pd.DataFrame(data_sheets['Wins'].columns).T
    header.columns = data_sheets['Wins'].columns
    for sheet in ['WinPct','Net','Meetings','Wins']:
        data_sheets[sheet] = pd.concat([header, data_sheets[sheet]], axis=0)
    return data_sheets


def save_h2h_excel(writer, data):
    for sheet in ['WinPct', 'Net', 'Meetings', 'Wins']:
        df = data[sheet].reset_index()
        df.rename({'index': 'Attacker ↓'}, axis=1, inplace=True)
        if sheet == 'WinPct':
            write_sheet(writer, df, sheet, layout="h2h_winpct", index=False, header=None)
        else:
            write_sheet(writer, df, sheet, layout="h2h_counts", index=False, header=None)
    writer.close()


def h2h_event_sheets(data, prelim_data):
    # !!! fix error OSError: Cannot save file into a non-existent directory: when save on new year
    for event_name in data:
        if event_name == 'OID' and NO_OID_FLAG:
            pass
        else:
            for section_choice in ['Prelims', 'All']:
                if section_choice == 'All':
                    writer = pd.ExcelWriter(ROOT + rf'\H2H\All Classes\{event_name}.xlsx',
                                            engine='xlsxwriter')
                elif SAVE_H2H_PRELIM_SHEETS:
                    writer = pd.ExcelWriter(
                        ROOT + rf'\H2H\All Classes (Prelims)\{event_name}.xlsx',
                                            engine='xlsxwriter')
                else:
                    continue
                data_sheets = calculate_h2h_data_sheets(event_name, section_choice, 
                                                        data, prelim_data)
                data_sheets = add_headers(data_sheets)
                save_h2h_excel(writer, data_sheets)  


def make_h2hs(df):
    data = collect_data(df)
    df = df[['Competitor','Tournament','Event','Code','P1','P2','P3','F1','F2','F3','F4','F5',
             'S1','S2','S3','Sc1','Sc2','Sc3','ScF','ScS']]
    data, prelim_data = run_pairwise_comparisons(df, data)
    h2h_event_sheets(data, prelim_data)
