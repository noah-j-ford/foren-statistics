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


def create_base_data(df_event):
    base_data = pd.DataFrame(set(df_event['Competitor']))  # gets unique competitors
    base_data.index = base_data[0]  # Set names as index
    base_data[0] = 0  # Set value for each name to 0
    base_data = base_data.to_dict()[0]  # convert back to dict
    return base_data
    

def collect_data(df):
    data = {e: {} for e in EVENT_LIST}
    temp = df[['Competitor','Tournament','Event','Code','P1','P2','P3','F1','F2','F3','F4','F5',
               'Sc1','Sc2','Sc3','ScF']]
    # !!! does temp NEED to be filtered?
    for event_name, df_event in temp.groupby('Event'):
        base_data = create_base_data(df_event)
        event_data = base_data.copy()
        for i, row in df_event.iterrows():
            event_data[row['Competitor']] = base_data.copy()
        data[str(event_name)] = event_data
    # `data` is a blank dictionary of 11 dictionaries that are full of blank dictionaries for
    # every competitor with key/value pairs of `opponent:0`; 
    # ex {'OO':{'Noah Ford':{'Zoe Keese':0, 'Rahul Guda':0,}}} etc.
    return data


def run_pairwise_comparisons(df, data):
    prelim_data = copy.deepcopy(data) 
    # .copy() only copies the outer layer of a dict 
    # .deepcopy() makes a copy of all nested dicts.
    ballot_data = {'Sc1':['P1'], 'Sc2':['P2'], 'Sc3':['P3'],
                   'ScF':['F1','F2','F3','F4','F5'], 'ScS':['S1','S2','S3']}
    for (tournament_name, event_name), df_event in progress(df.groupby(['Tournament', 'Event'])):
        for section_name, cols in ballot_data.items():
            # Skip if none of the ballot columns exist in this event
            valid_cols = [c for c in cols if c in df_event.columns]
            if not valid_cols:
                continue
            
            is_prelim = True if section_name in ['Sc1', 'Sc2', 'Sc3'] else False
            for section, df_section in df_event.groupby(section_name):
                competitors = df_section['Competitor'].to_numpy()
                n = len(competitors)
                wins_matrix = np.zeros((n, n), dtype=int)
                
                # Tally wins one judge at a time
                for col in valid_cols:
                    ranks = df_section[col].to_numpy()
                    # Compare each competitor's rank (column) against every other rank (row)
                    wins_matrix += (ranks[:, None] < ranks[None, :])
                
                for i, attacker in enumerate(competitors):
                    for j, defender in enumerate(competitors):
                        wins = int(wins_matrix[i, j])
                        if wins > 0:
                            data[event_name][attacker][defender] += wins
                            if is_prelim:
                                prelim_data[event_name][attacker][defender] += wins
                
                
                
                
                # df_section.reset_index(drop=True, inplace=True)
                # n_competitors = df_section.shape[0]
                # pairwise_matrix = np.zeros((n_competitors, n_competitors))
                # # iterate over every combination of candidates
                # for i in range(n_competitors):
                #     for j in range(i+1, n_competitors):
                #         # calculate the number of times candidate i was ranked above candidate j
                #         i_better_count = 0
                #         j_better_count = 0
                #         for k in range(len(cols)):
                #             col = cols[k]
                #             if df_section.loc[i, col] < df_section.loc[j, col]:
                #                 i_better_count += 1
                #             elif df_section.loc[j, col] < df_section.loc[i, col]:
                #                 j_better_count += 1
                #         # add the result to the matrix
                #         pairwise_matrix[i, j] = i_better_count
                #         pairwise_matrix[j, i] = j_better_count  
                # pairwise_df = pd.DataFrame(pairwise_matrix, 
                #                            index=df_section['Competitor'].values,
                #                            columns=df_section['Competitor'].values)
                # for attacker in pairwise_df.index:
                #     for defender in pairwise_df.columns:
                #         data[event_name][attacker][defender] += int(pairwise_df.loc[attacker,
                #                                                                     defender])
                #         if is_prelim:
                #             prelim_data[event_name][attacker][defender] += int(pairwise_df.loc[attacker, defender])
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
    for event_name in data:
        if event_name == 'OID' and NO_OID_FLAG:
            pass
        else:
            for section_choice in ['Prelims', 'All']:
                if section_choice == 'All':
                    writer = pd.ExcelWriter(ROOT + rf'\Code\H2H\All Classes\{event_name}.xlsx',
                                            engine='xlsxwriter')
                elif SAVE_H2H_PRELIM_SHEETS:
                    writer = pd.ExcelWriter(ROOT + rf'\Code\H2H\All Classes (Prelims)\{event_name}.xlsx',
                                            engine='xlsxwriter')
                else:
                    continue
                data_sheets = calculate_h2h_data_sheets(event_name, section_choice, data, prelim_data)
                data_sheets = add_headers(data_sheets)
                save_h2h_excel(writer, data_sheets)  


def make_h2hs(df):
    data = collect_data(df)
    df = df[['Competitor','Tournament','Event','Code','P1','P2','P3','F1','F2','F3','F4','F5','S1','S2','S3','Sc1','Sc2','Sc3','ScF','ScS']]
    data, prelim_data = run_pairwise_comparisons(df, data)
    h2h_event_sheets(data, prelim_data)
