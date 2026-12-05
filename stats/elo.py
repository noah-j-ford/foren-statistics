"""
Uses:
    Competitor Stats.xlsx
    Sections (ELO).xlsx
    Results.xlsx
    Sections (Master).xlsx
    *Competitor Stats ({most_recent_tournament}).xlsx
    *Sections (ELO) ({most_recent_tournament}).xlsx
    
Updates:
    Sections by Room.xlsx             [fka: Sections (ELO).xlsx]
Creates:
    ELO.xlsx
    ELO ({most_recent_tournament}).xlsx
"""

import os
import pandas as pd
import numpy as np
from multielo import MultiElo, Player
from config import EVENT_LIST, ROOT, YEAR, TOURNAMENTS, BASE_RATING, K_VALUE, D_VALUE, EXP
from formatting import write_sheet
import utils as util
from reports.timing import progress


def map_tournament_order_onto_spreadsheet(df):
    df['Tournament_ID'] = df['Tournament'].map(TOURNAMENTS[YEAR])
    return df.sort_values(by=['Tournament_ID', 'Event', 'Round', 'Sect.'], ignore_index=True)


def create_elo_sections_sheet(df_results, df_sections):
    df_results['Unique_ID'] = (
        df_results['Tournament'].astype(str)
        + df_results['Event'].astype(str)
        + df_results['Code'].astype(str)
    )
    
    results_indexed = df_results.set_index('Unique_ID')
    id_dict = results_indexed['Competitor'].to_dict()

    cols = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'F1', 'F2', 'F3', 'F4', 'F5', 'S1', 'S2', 'S3']
    data = results_indexed[cols].to_dict()

    df_sections = map_tournament_order_onto_spreadsheet(df_sections)
    nums = [str(i) for i in range(1, 9)]
    for num in nums:
        sp_clean = df_sections[f'Sp{num}'].fillna('').astype(str)
        df_sections[f'Sp{num}'] = sp_clean
        df_sections[f'ID{num}'] = df_sections['Tournament'] + df_sections['Event'] + sp_clean
        df_sections[f'Name{num}'] = df_sections[f'ID{num}'].map(id_dict)
    
    rd = df_sections['Round'].astype(str)
    tourn = df_sections['Tournament']
    sect = df_sections['Sect.']
    j_count = df_sections['JudgeCount']

    is_nq = tourn.isin(['NQ_N', 'NQ_S', 'NQ_N DX', 'NQ_S DX'])
    is_flighted = tourn.isin(['LSW', 'Millard South'])  
    # !!! WHY DOES MY FLIGHTED TOURNAMENT CHECK NOT NEED OTHER FLIGHTED TOURNAMENTS? 
    # MILLARD SOUTH ISN'T FLIGHTED. THAT'S NOT WHAT FLIGHTED MEANS
        # it isn't "is flighted", it's "is two round but has three ranks", right?
        # 

    # Vectorized assignment of which ballot column (P1, F1, S1, etc.) feeds A, B, and C
    conditions = [
        (rd == 'Final') & (sect == 'Champs'),
        (rd == 'Final'),
        (rd == 'Semifinal'),
        (j_count == 1) & (~is_flighted),
        (j_count == 1) & is_flighted & (rd == '1'),
        (j_count == 1) & is_flighted,
        is_nq & (rd == '1'),
        is_nq & (rd == '2'),
        is_nq & (rd == '3'),
        (j_count == 2) & (rd == '1'),
        (j_count == 2) & (rd == '2'),
    ]
    choices_a = ['F1', 'F1', 'S1', 'P' + rd, 'P1', 'P3', 'P1', 'P3', 'P5', 'P1', 'P2']
    choices_b = ['F2', '',   'S2', '',       '',   '',   'P2', 'P4', 'P6', 'P2', 'P3']
    choices_c = ['F3', '',   'S3', '',       '',   '',   '',   '',   '',   '',   '']

    df_sections['_ColA'] = np.select(conditions, choices_a, default='')
    df_sections['_ColB'] = np.select(conditions, choices_b, default='')
    df_sections['_ColC'] = np.select(conditions, choices_c, default='')

    # Pre-initialize A1-C8 as nullable integer ('Int64') BEFORE the loop          # <-- CHANGED
    for letter in ['A', 'B', 'C']:                                               # <-- CHANGED
        for num in nums:                                                         # <-- CHANGED
            df_sections[f'{letter}{num}'] = pd.Series(pd.NA, index=df_sections.index, dtype='Int64')

    # Map each speaker column in bulk grouped by the assigned ballot column
    for letter in ['A', 'B', 'C']:
        for ballot_col, group in df_sections.groupby(f'_Col{letter}'):
            if ballot_col in data:
                for num in nums:
                    mapped = group[f'ID{num}'].map(data[ballot_col]).astype('Int64')  # <-- CHANGED
                    df_sections.loc[group.index, f'{letter}{num}'] = mapped

    df_sections = df_sections.drop(columns=['_ColA', '_ColB', '_ColC'])
    df = map_tournament_order_onto_spreadsheet(df_sections)
    df.to_excel(ROOT + r'\Sections by Room.xlsx', index=False)
    return df


def create_full_competitor_dict(df):
    elo_data = {e: {} for e in EVENT_LIST}
    for event_name, df_event in df.groupby('Event'):
        for i, row in df_event.iterrows():
            player_temp = Player(row['Competitor'], rating=BASE_RATING)
            elo_data[event_name].update({row['Competitor']:player_temp})
    return elo_data    


def initialize_elo():
    Elos = {}
    Elos['Elo'] = MultiElo(k_value=K_VALUE,
                   d_value=D_VALUE, 
                   score_function_base=EXP)
    
    Elos['StableElo'] = MultiElo(k_value=(K_VALUE*.75), 
                         d_value=D_VALUE, 
                         score_function_base=EXP)
    
    Elos['ChampsElo'] = MultiElo(k_value=K_VALUE/3,
                         d_value=D_VALUE,
                         score_function_base=EXP)
    
    Elos['StableChampsElo'] = MultiElo(k_value=(K_VALUE*.75)/3,
                               d_value=D_VALUE,
                               score_function_base=EXP)
    
    return Elos


def calculate_elo_scores(df, elo_data, Elos):
    # Yeah so the issue here is that you fill all the blanks when creating the sheet with
    # blank strings ('') instead of np.nan so the columns are strings, but before when you saved
    # and then reloaded that pandas just reads in the blank cells assuming as nan and its fine
    # TL;DR - fix the ''s
    df = pd.read_excel(ROOT + r'\Sections by Room.xlsx')
    largest_section_size = len(df.filter(regex='Sp').columns)
    for i, row in progress(df.iterrows(), total=len(df)):
        event_name, tournament_id = row['Event'], row['Tournament_ID']
        data = util.create_container(['Name', 'A', 'B', 'C'])
        for j in [f'{k+1}' for k in range(largest_section_size)]:
            for column in ['Name','A','B','C']:
                rank = row[f'{column}{j}']
                if pd.notna(rank):
                    data[column].append(rank)
        for ballot in [data['A'], data['B'], data['C']]:
            if len(ballot) > 0:
                current_elo = {}
                for competitor_name in data['Name']:
                    Player = elo_data[event_name][competitor_name]
                    current_elo[competitor_name] = Player.rating
                competitor_rank_order = [x for _, x in sorted(zip(ballot, data['Name']))]  
                # !!! make this zip into a util func (well, it is only used in elo.py.....)
                ordered_elo = [x for _, x in sorted(zip(ballot, current_elo.values()))]
                if row['Sect.'] == 'Champs':
                    new_elo = Elos['ChampsElo'].get_new_ratings(ordered_elo)
                    new_stable_elo = Elos['StableChampsElo'].get_new_ratings(ordered_elo)
                else:
                    new_elo = Elos['Elo'].get_new_ratings(ordered_elo)
                    new_stable_elo = Elos['StableElo'].get_new_ratings(ordered_elo)
                for j, competitor_name in enumerate(competitor_rank_order):
                    Player = elo_data[event_name][competitor_name]
                    selected_new_elo = (
                        new_stable_elo[j] if Player.count_games() >= 20 else new_elo[j]
                        )
                    if row['Sect.'] in ['Champs', 'Honors', 'Merit', 'Consi', 'Semis']:
                        if selected_new_elo > Player.rating:
                            # Change Elo value ONLY if boosted by the round
                            Player.update_rating(selected_new_elo, date=tournament_id)
                        else:  
                            # Otherwise, update_rating to increase the count but keep value
                            Player.update_rating(Player.rating, date=tournament_id)
                    else:
                        Player.update_rating(selected_new_elo, date=tournament_id)
    return elo_data


def create_elo_spreadsheet(elo_data):
    rows = []
    for event_name, competitor_dict in elo_data.items():
        for competitor_name, competitor in competitor_dict.items():
            rows.append((event_name, competitor_name, competitor.rating, competitor.count_games()))
    df_elo = pd.DataFrame(rows, columns=['Event', 'Competitor', 'ELO', 'Ballots'])
    return df_elo.sort_values(
        by=['Event', 'ELO', 'Ballots'], ascending=[True, False, False], ignore_index=True
    )


def expand_elo_stats(df_elo, df_competitors):
    df_elo['ID'] = df_elo['Competitor'] + df_elo['Event']
    df_team = df_competitors.loc[:, ['Competitor','Tm','Class','District']]
    df_team.index = df_team['Competitor']
    df_team.drop(['Competitor'],axis=1,inplace=True)
    for column in df_team.columns:
        data = df_team[[column]].to_dict()[column]
        df_elo[column] = df_elo['Competitor'].map(data)
    df_stats = df_competitors.loc[:, ['Competitor', 'Event', 'AvgRk', 'AvgChampsRk', 'Up%',
                                      'Break%', 'DepthPts']]
    df_stats['ID'] = df_stats['Competitor']+df_stats['Event']
    df_stats.index = df_stats['ID']
    df_stats.drop(['ID','Competitor','Event'], axis=1, inplace=True)
    for column in df_stats.columns:
        data = df_stats[[column]].to_dict()[column]
        df_elo[column] = df_elo['ID'].map(data)
    df_elo.drop(['ID'],axis=1,inplace=True)
    df_elo = df_elo[['Event', 'Competitor', 'Tm', 'ELO', 'Ballots', 'AvgRk', 'AvgChampsRk', 'Up%', 
                     'Break%', 'DepthPts', 'Class', 'District']]
    return df_elo


def calculate_winpct(prelims=False):
    p = "" if not prelims else " (Prelims)"
    directory = ROOT + rf'\H2H\All Classes{p}'
    frames = []
    for subdir, dirs, files in os.walk(directory):
        for file in files:
            event_name = file.removesuffix('.xlsx')
            path = os.path.join(subdir, file)

            df_percent = pd.read_excel(path, sheet_name='WinPct', index_col=0).astype(float)
            df_meetings = pd.read_excel(path, sheet_name='Meetings', index_col=0).astype(float)
            
            total_meetings = df_meetings.sum(axis=1)
            weighted_wins = (df_percent * df_meetings).sum(axis=1)
            win_pct = (weighted_wins / total_meetings).fillna(0).round(2)

            df_winpct = pd.DataFrame({
                'Event': event_name,
                'Competitor': df_percent.index,
                'Win%': win_pct.to_numpy(),
            })
            frames.append(df_winpct)
    df = pd.concat(frames, ignore_index=True)
    return df.sort_values(by=['Event', 'Competitor'], ignore_index=True)


def add_winpct(df_elo):
    df_winpct = calculate_winpct()[['Event', 'Competitor', 'Win%']]
    df_prelim_winpct = (
        calculate_winpct(prelims=True)[['Event', 'Competitor', 'Win%']]
        .rename(columns={'Win%': 'Pre%'})
    )
    df_elo = df_elo.merge(df_winpct, on=['Event', 'Competitor'], how='left')
    df_elo = df_elo.merge(df_prelim_winpct, on=['Event', 'Competitor'], how='left')
    return df_elo
    

def create_elo_tiers(df):
    tiers = {"F":  517,          # 0-517
             "D-": 610,          # 518-610
             "D":  750,          # 611-750
             "D+": 850,          # 751-850   manual break added
             "C-": 956,          # 851-956
             "C":  1023,         # 957-1023 
             "C+": 1132,         # 1024-1132
             "B-": 1229,         # 1133-1229
             "B":  1271,         # 1230-1271
             "B+": 1347,         # 1272-1347
             "A-": 1413,         # 1348-1413
             "A":  1488,         # 1414-1488
             "A+": 1600,         # 1489-1600
             "S":  1742,         # 1601-1742
             "S+": float("inf"), # 1742+
             } 
    df['Tier'] = pd.cut(                         # pd.cut converts continuous -> ordinal data
        df['ELO'],                               # continuous variable to cut into discrete bins
        bins = [-float("inf"), *tiers.values()], # cutoff values with minimum -inf prepended           
        labels = list(tiers.keys()),             # tier names (letter grades)
        right = True,                            # cutoff values are inclusive as a maximum; 
        include_lowest = True,                   # lowest boundary (0) is included in bottom
        )
    return df


def save_elo_formatting(df, most_recent_tournament=False):
    for column in ['ELO','Up%','Break%']:
        df[column] = round(df[column])
    for column in ['AvgRk','AvgChampsRk']:
        df[column] = round(df[column],2)
    df = create_elo_tiers(df)
    df = df[['Event', 'Competitor', 'Tm', 'ELO', 'Ballots', 'AvgRk', 'AvgChampsRk',
             'Up%', 'Break%', 'Win%', 'Pre%', 'Class', 'District', 'Tier','DepthPts']]
    
    if not most_recent_tournament:
        writer = pd.ExcelWriter(ROOT + r'\ELO.xlsx', engine='xlsxwriter')
    else:
        writer = pd.ExcelWriter(ROOT + rf'\ELO\ELO ({most_recent_tournament}).xlsx',
                                engine='xlsxwriter')
    write_sheet(writer, df, "ELO", layout="elo", index=False)
    return writer


def save_h2h_formatting(writer, df, event):
    df = df.T.reset_index().T  # turns column names into row
    df = df.reset_index()
    write_sheet(writer, df, event, layout="h2h_master", index=False, header=None)


def attach_h2h_data(writer):
    # Hi Noah. I'm choosing to store all dfs in this dictionary instead of replacing all
    # master[event_name]'s to a simple `df` for the sake of debugging. 
    # You can access everything in `master` at once; `df` would store one frame at a time.
    master = {}  
    for subdir, dirs, files in os.walk(ROOT + r'\H2H\All Classes'):
        for file in files:
            event_name = file.replace('.xlsx','')
            path = os.path.join(subdir, file)
            data = {}
            for sheet in ['WinPct', 'Net', 'Meetings', 'Wins']:
                data[sheet] = pd.read_excel(path, sheet_name=sheet)
                data[sheet] = data[sheet].astype(str)
                data[sheet].index = data[sheet].columns[1:]
            master[event_name] = (
                data['WinPct'] + ' / ' +
                data['Net'] + ' / ' + 
                data['Meetings'] + ' / ' + 
                data['Wins']
                )
            master[event_name].drop([0], axis=1, inplace=True)
            master[event_name].replace('nan / 0 / 0 / 0', '-', inplace=True)
            save_h2h_formatting(writer, master[event_name], event_name)  
    writer.close()


def run_elo(stats_by_competitor, sections_by_room, most_recent_tournament=False):
    Elos = initialize_elo()
    elo_data = create_full_competitor_dict(stats_by_competitor)
    elo_data = calculate_elo_scores(sections_by_room, elo_data, Elos)
    df_elo = create_elo_spreadsheet(elo_data)
    df_elo = expand_elo_stats(df_elo, stats_by_competitor)
    df_elo = add_winpct(df_elo)
    writer = save_elo_formatting(df_elo, most_recent_tournament=most_recent_tournament)
    attach_h2h_data(writer)
    return df_elo
