"""
Catch-all for edge cases that clutter the main pipeline. Primarily handling of tournaments with
separate elimination round tables when having semifinals (LSW), five-judge finals (LSW), Duo and 
Duet appearing at the same tournament (LSW), and also a manual update for 25-26 nat quals info semis
"""

import pandas as pd
import numpy as np
from config import YEAR, F_COLS, EDG_COLS, EDG_COLS_B, EDG_COLS_C, EDG_FSTATS, EDG_SSTATS
import utils as util

def process_df_finals(df):
    df_finals = pd.DataFrame()
    df = util.drop_headers(df, 'Final round')

    df.reset_index(drop=True, inplace=True)
    for event_name, df_event in df.groupby('Event'):
        #Drops Event header
        df_event = util.drop_event_header(df_event)
        df_event.reset_index(drop=True, inplace=True)

        columns = df_event.iloc[0,:].to_list()
        [columns[-3], columns[-2], columns[-1]] = ['Event', 'Tournament', 'Break']
        df_event.columns = columns

        df_event = util.drop_headers(df_event, columns[0])  # drop table headers
        try:
            df_event.drop(['Judges'], axis=1, inplace=True)
        except KeyError:
            pass
        df_event = df_event.dropna(axis=1, how='all')

        if len(df_event.columns) == 16:
            df_event.columns = EDG_COLS
        elif len(df_event.columns) == 14:  #OID Champs at LSW 2026
            df_event.columns = EDG_COLS_B
            df_event['CumeT'] = np.nan
            df_event['RecipsT'] = np.nan

            df_event['temp'] = (
                df_event['FinalResult'].fillna(0).astype(int).astype(str) + '_' +
                df_event['Break'].fillna(0).astype(int).astype(str)
                )

            df_event['FinalResult'] = df_event['temp'].apply(correct_oid_finalresult)
            df_event.drop(['temp'],axis=1,inplace=True)

        elif len(df_event.columns) == 12:  #OID Honors? I Presume?
            df_event.columns = EDG_COLS_C
            df_event['F4'] = np.nan
            df_event['F5'] = np.nan
            df_event['CumeT'] = np.nan
            df_event['RecipsT'] = np.nan

            df_event['temp'] = (
                df_event['FinalResult'].fillna(0).astype(int).astype(str) + '_' +
                df_event['Break'].fillna(0).astype(int).astype(str)
                )

            df_event['FinalResult'] = df_event['temp'].apply(correct_oid_finalresult)
            df_event.drop(['temp'],axis=1,inplace=True)

        else:
            print(f"Something is wrong with: {event_name}")

        column_order = EDG_COLS
        df_event = df_event.reindex(columns=column_order)
        df_finals = pd.concat([df_finals, df_event], axis=0)

    df_finals = df_finals.apply(util.safe_to_numeric)
    df_finals.reset_index(drop=True, inplace=True)
    return df_finals


def create_semi_sections_column(df):
    semi_sections, char = [[], 64] #ord('A') = 65, 'B' = 66, etc.
                                   #There's an initial header that will always add 1
                                   #on the first loop, so this is 64 instead of 65
    event_flag = 'DI'

    for _, row in df.iterrows():
        cell = row[0]
        event = row['Event']
        if event != event_flag:
            char = 64
            event_flag = event
        if cell.endswith(' round'):
            char +=1
        semi_sections.append(chr(char))
    df['SemiSec'] = semi_sections
    return df


def process_df_semis(df):
    df.reset_index(drop=True, inplace=True)
    df = create_semi_sections_column(df)

    df = df.dropna(axis=1, how='all')
    df = util.drop_headers(df, 'Semifinal round')
    df = util.drop_nan_rows(df, 3)  #drops semifinalist rows not in that section (and are thus nan)

    columns = df.iloc[0,:].to_list()
    columns[-4], columns[-3], columns[-2], columns[-1] = 'Event', 'Tournament', 'Break', 'SemiSec'
    columns[3], columns[4], columns[5] = 'S1', 'S2', 'S3'

    df.columns = columns
    df = util.drop_headers(df, columns[0])  # drop table headers
    df.rename({'Name':'Competitor',
               'All ranks':'CumeST',
               'All':'RecipsST',
               'Rank':'CumeS',
               'Recips':'RecipsS',
               'Place':'SemiResult'},
              axis=1, inplace=True)

    df = df.apply(util.safe_to_numeric)

    # Sorting by primary and secondary score columns within each group
    df.sort_values(by=['Event', 'SemiSec', 'CumeS', 'RecipsS'],
                   ascending=[True, True, True, False], inplace=True)
    # Ranking scores within each Event and Semifinal Section
    df['SemiRdRk'] = df.groupby(['Event', 'SemiSec']).cumcount() + 1

    df.reset_index(drop=True, inplace=True)
    return df


def create_finals_list(df):
    break_codes = {
        "Final":1, "Next-in Final":2, "Merit Final":3, "Consolation Final":4, "Semifinal":5,
        }
    finals_list, finals_name = [], ""
    for _, row in df.iterrows():
        cell = row[0]
        if cell.endswith(' round'):
            finals_name = cell.replace(' round','')
        finals_list.append(finals_name)
    df['Break'] = finals_list
    df['Break'] = df['Break'].map(break_codes)
    return df


def process_df_elim(df, sheet, tournament_name):
    df = util.drop_headers(df, 'Elimination round results')
    df.reset_index(drop=True, inplace=True)
    event_column_list = util.create_event_column_list(df, tournament_name)
    df['Event'] = event_column_list
    df['Tournament'] = sheet

    df = util.drop_headers(df, tournament_name)
    df = util.drop_nan_rows(df, 0)

    df = create_finals_list(df)

    df_finals = df[df['Break'] == 1]
    df_finals = process_df_finals(df_finals)

    df_semis = df[df['Break'] == 5]
    df_semis = process_df_semis(df_semis)

    return df_finals, df_semis


def append_semi_and_finals_data(df, df_finals, df_semis):
    for temp in [df, df_finals, df_semis]:
        temp['Event'] = temp['Event'].astype(str).str.upper()  # "INF" was converted to infinity
        temp['ID'] = temp['Code'] + temp['Event']
    df_finals.index = df_finals['ID']
    df_semis.index = df_semis['ID']

    data_finals = util.create_container(EDG_FSTATS)
    data_semis = util.create_container(EDG_SSTATS)
    for _, row in df.iterrows():
        ID = row['ID']
        for column, f_list in data_finals.items():
            if ID in df_finals['ID'].to_list():
                f_list.append(df_finals.loc[ID, column])
            else:
                f_list.append(np.nan)
        for column, s_list in data_semis.items():
            if ID in df_semis['ID'].to_list():
                s_list.append(df_semis.loc[ID, column])
            else:
                s_list.append(np.nan)
    df_finals, df_semis = pd.DataFrame(data_finals), pd.DataFrame(data_semis)
    df = pd.concat([df, df_finals, df_semis], axis=1)
    return df


def check_for_elim_rounds(df, sheet, tournament_name):
    try:
        idx = df[0].to_list().index('Elimination round results')-2
        df_elim = df.iloc[idx:,:]
        df = df.iloc[:idx,:]
        df = df.dropna(axis=1, how='all')
        df_finals, df_semis = process_df_elim(df_elim, sheet, tournament_name)
        return df, df_finals, df_semis
    except ValueError:
        return df, None, None


def attach_elim_data(df, df_finals, df_semis):
    df = append_semi_and_finals_data(df, df_finals, df_semis)
    df['Finals'] = (
        df['F1'].fillna(0).astype(int).astype(str) + ', ' +
        df['F2'].fillna(0).astype(int).astype(str) + ', ' +
        df['F3'].fillna(0).astype(int).astype(str) + ', ' +
        df['F4'].fillna(0).astype(int).astype(str) + ', ' +
        df['F5'].fillna(0).astype(int).astype(str)
        )
    df['Finals'] = df['Finals'].replace('0, 0, 0, 0, 0', np.nan)

    df.drop(F_COLS, axis=1, inplace=True)
    df = manually_fix_oids(df)
    df.rename({'CumeF':'Rank',
               'RecipsF':'Recips',
               'FinalResult':'Finals.1'},
              axis=1, inplace=True)
    return df


def correct_oid_finalresult(x):
    replacements = {'1':'','2':' (X)','3':' (Y)','4':' (Z)'}
    final_rd_rk = x.split('_')[0]
    break_value = x.split('_')[1]
    value = final_rd_rk + replacements[break_value]
    return value


def manually_fix_oids(df):
    manual_dict = {
        '24-25': {
            'D135OID':
                 {'Finals':'1, 1, 1', 'CumeF':3,'RecipsF':3,'FinalResult':'1 (X)'},
            'I118OID':
                 {'Finals':'2, 2, 2', 'CumeF':6, 'RecipsF':1.5, 'FinalResult':'2 (X)'},
            'H107OID':
                 {'Finals':'3, 3, 3', 'CumeF':9, 'RecipsF':1, 'FinalResult':'3 (X)'},
            'H102OID':
                 {'Finals':'4, 4, 4', 'CumeF':12, 'RecipsF':0.75, 'FinalResult':'4 (X)'},
            'Z110OID':
                 {'Finals':'1, 3, 1', 'CumeF':5, 'RecipsF':2.33, 'FinalResult':'1 (Y)'},
            'J105OID':
                 {'Finals':'4, 1, 2', 'CumeF':7, 'RecipsF':1.75, 'FinalResult':'2 (Y)'},
            'AK107OID':
                 {'Finals':'3, 2, 3', 'CumeF':8, 'RecipsF':1.17, 'FinalResult':'3 (Y)'},
            'Z105OID':
                 {'Finals':'2, 4, 4', 'CumeF':10, 'RecipsF':1, 'FinalResult':'4 (Y)'},
             },
        '25-26': {
            'T101OID':
                 {'Finals':'1, 2, 1', 'CumeF':4, 'RecipsF':2.5, 'FinalResult':'1 (X)'},
            'AA109OID':
                 {'Finals':'2, 1, 2', 'CumeF':5, 'RecipsF':2, 'FinalResult':'2 (X)'},
            'SS131OID':
                 {'Finals':'3, 4, 3', 'CumeF':10, 'RecipsF':0.92, 'FinalResult':'3 (X)'},
            'GG101OID':
                 {'Finals':'4, 3, 4', 'CumeF':11, 'RecipsF':0.83, 'FinalResult':'4 (X)'},
            },
        }
    df.index = df['ID']
    for code, data in manual_dict[YEAR].items():
        for variable in data:
            df[variable] = df[variable].astype(object)
            df.at[code, variable] = manual_dict[YEAR][code][variable]

    df.reset_index(drop=True, inplace=True)
    df.drop(['ID'],axis=1,inplace=True)
    return df


def fix_lsw_duo_prelims(df):
    data = []
    for _, row in df.iterrows():
        event_name = row['Event']
        prelim_result = row['PrelimResult']
        if event_name == 'DUO':
            if prelim_result > 24:  #24 is the number of duet entries
                prelim_result = prelim_result-24
        data.append(prelim_result)
    df['PrelimResult'] = data
    return df


def manually_update_nat_quals_info_semis(df):
    update_data = {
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
    for i, row in df.iterrows():
        if row['Tournament'] == 'NQ_N':
            if row['Event'] == 'INF':
                if row['Competitor'] in update_data.keys():
                    data = update_data[row['Competitor']]
                    for column, value in data.items():
                        col_index = df.columns.to_list().index(column)
                        df.iat[i, col_index] = value
    return df
