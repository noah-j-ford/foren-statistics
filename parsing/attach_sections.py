"""
Takes the canonical Sections by Room sheet and produces per-competitor, per-round views. This data
is used to attach the section name, section size, and judge names to each row in Results by Entry.

Uses:
    - Sections by Room.xlsx
Creates:
    - Results by Entry.xlsx
"""

import pandas as pd
import numpy as np
from config import ROOT, ROUND_NAMES, NAT_QUALS_SHEETS
from config import SP_COLS, F_COLS, S_COLS, SC_COLS, SZ_COLS, J_COLS, JF_COLS, JS_COLS
import utils as util
from reports.timing import progress


def create_identifier_column(df):
    df['Code'] = df['Code'].astype(str)
    df['IndexString'] = df['Code'] + df['Tournament'] + df['Event']
    return df


def create_sections_by_entry_sheet(df_results, df_sections):
    OUT_COLS = ['Tournament', 'Event', 'Code', 'Round', 'Sect.', 'JudgeCount',
                'Judge', 'J2', 'J3', 'J4', 'J5', 'RoundSize', 'SpkOrder'] + SP_COLS

    STAT_COLS = ['Sect.', 'JudgeCount', 'Judge', 'J2', 'J3', 'J4', 'J5'] + SP_COLS

    sec = df_sections.reset_index(drop=True)
    sp1_index = sec.columns.to_list().index('Sp1')
    code_cols = list(sec.columns[sp1_index:])

    # one row per section with per-section fields
    core = sec[['Tournament', 'Event'] + STAT_COLS].copy()
    core['Round'] = sec['Round'].astype(str)
    core['RoundSize'] = 8 - sec[code_cols].isna().sum(axis=1)  # 8 is max section size
    core['_sec_ord'] = np.arange(len(sec))

    # one row per (section, slot) holding a code; SpkOrder = slot position (1-based)
    slots = []
    for k, c in enumerate(code_cols):
        s = core.copy()
        s['Code'] = sec[c].values
        s['SpkOrder'] = k + 1
        slots.append(s[s['Code'].notna()])
    long = pd.concat(slots, ignore_index=True)

    long = (long.sort_values(['_sec_ord', 'SpkOrder'], kind='stable')
                .drop_duplicates(['Tournament', 'Event', 'Round', 'Code'], keep='first'))

    res = df_results[['Code', 'Tournament', 'Event']].reset_index(drop=True)
    res['_res_ord'] = np.arange(len(res))

    have = pd.MultiIndex.from_frame(sec[['Tournament', 'Event']].drop_duplicates())
    missing = ~pd.MultiIndex.from_frame(res[['Tournament', 'Event']]).isin(have)
    if missing.any():
        raise KeyError(res.loc[missing, ['Tournament', 'Event']].drop_duplicates().values.tolist())

    df = res.merge(long.drop(columns='_sec_ord'), on=['Code', 'Tournament', 'Event'], how='inner')

    rank = {r: i for i, r in enumerate(ROUND_NAMES)}
    df['_rr'] = df['Round'].map(rank)
    if df['_rr'].isna().any():
        raise KeyError(df.loc[df['_rr'].isna(), 'Round'].unique().tolist())

    df = df.sort_values(['_res_ord', '_rr'], kind='stable')[OUT_COLS]
    df.index = np.zeros(len(df), dtype=np.int64)
    df = create_identifier_column(df)
    return df


#### Section Alignment
def create_judge_round_data(df_results, df_sections):
    data = util.create_container(J_COLS + F_COLS + S_COLS)
    sections = util.create_container(ROUND_NAMES)
    sizes = util.create_container(ROUND_NAMES)
    for _, row in progress(df_results.iterrows(), total=len(df_results)):
        index_string = str(row['Code'])+row['Tournament']+row['Event']
        df_competitor = df_sections[df_sections['IndexString'] == index_string]
        if len(df_competitor) < 1:
            print(index_string)
        for rd in ROUND_NAMES:
            # formerly get_sections_and_sizes
            try:
                # get index of what round row to access in `j`
                j = df_competitor['Round'].to_list().index(rd)
                # get the section name for that round
                sections[rd].append(df_competitor['Sect.'].to_list()[j])
                # get the round size for that round
                sizes[rd].append(df_competitor['RoundSize'].to_list()[j])
            except ValueError:
                sections[rd].append('')
                sizes[rd].append('')
            # !!! move get_sections_and_sizes back out, but inside the loop here
            if row['Tournament'] in NAT_QUALS_SHEETS:
                try:
                    j = df_competitor['Round'].to_list().index(rd)
                    judge_count = df_competitor['JudgeCount'].to_list()[j]
                    if rd == '1':
                        data['J1'].append(df_competitor['Judge'].to_list()[j])
                        data['J2'].append(df_competitor['J2'].to_list()[j])
                    elif rd == '2':
                        data['J3'].append(df_competitor['Judge'].to_list()[j])
                        data['J4'].append(df_competitor['J2'].to_list()[j])
                    elif rd == '3':
                        data['J5'].append(df_competitor['Judge'].to_list()[j])
                        data['J6'].append(df_competitor['J2'].to_list()[j])
                    elif rd == 'Final':
                        data['F1'].append(df_competitor['Judge'].to_list()[j])
                        data['F2'].append(df_competitor['J2'].to_list()[j])
                        data['F3'].append(df_competitor['J3'].to_list()[j])
                        for column in ['F4','F5']:
                            data[column].append('')
                    elif rd == 'Semifinal':
                        data['S1'].append(df_competitor['Judge'].to_list()[j])
                        data['S2'].append(df_competitor['J2'].to_list()[j])
                        data['S3'].append(df_competitor['J3'].to_list()[j])
                except ValueError:
                    if rd == 'Final':
                        for column in ['F1','F2','F3','F4','F5']:
                            data[column].append('')
                    elif rd == 'Semifinal':
                        for column in ['S1','S2','S3']:
                            data[column].append('')
                    elif rd == '3':
                        for column in ['J5','J6']:
                            data[column].append('')
                    else:
                        print(rd, row['Code'], row['Event'])
            else:
                if rd == '1':
                    # only add a blank once, hence why rd == 1. Every tournament has Rd1,
                    # but that is otherwise arbitrary
                    for column in ['J4','J5','J6']:
                        data[column].append('')
            #### Mid-Tournament drops
            #(if they competed round 1 but nothing else;
            #code handles post-round 2 drops already)
                if len(df_competitor) == 1 and rd=='1' and df_competitor['JudgeCount'].to_list()[0] == 1: #You need to have JudgeCount!
                    data['J2'].append('')
                try:
                    j = df_competitor['Round'].astype(str).to_list().index(rd)
                    judge_count = df_competitor['JudgeCount'].to_list()[j]
                    if rd == '2' and judge_count == 2:
                        data['J2'].append(df_competitor['Judge'].to_list()[j])
                        data['J3'].append(df_competitor['J2'].to_list()[j])
                    elif rd == '2' and judge_count == 1 and df_competitor['JudgeCount'].to_list()[j-1] == 2:
                        #If there's 1 judge in Rd2 but the previous Rd had 2 judges
                        data['J3'].append(df_competitor['Judge'].to_list()[j])
                    elif rd == '1' and judge_count == 2:
                        data['J1'].append(df_competitor['Judge'].to_list()[j])
                        data['J2'].append(df_competitor['J2'].to_list()[j])
                    elif rd in ['1','2','3'] and judge_count == 1:
                        data[f'J{rd}'].append(df_competitor['Judge'].to_list()[j])
                    elif rd == 'Final' and row['Tournament'] == 'Doane' and row['Event'] == 'OID':
                        data['J1'].append(df_competitor['Judge'].to_list()[j])
                        data['J2'].append(df_competitor['J2'].to_list()[j])
                        data['J3'].append(df_competitor['J3'].to_list()[j])
                        for column in ['F1','F2','F3','F4','F5']:
                            data[column].append('')
                    # Hi noah. There's totally a
                        # elif rd == 'Final': , data['F1'] append Judge no matter what,
                        # then determine how J2-J# should be handled based on judge count
                        # Also. JUST CHANGE `JUDGE` TO `J1`, IT'LL MAKE YOUR LIFE SO MUCH
                        # EASIER!!!!
                    elif rd == 'Final' and judge_count == 5: #5-judge LSW Champs
                        data['F1'].append(df_competitor['Judge'].to_list()[j])
                        for k in range(2,6):
                            data[f'F{k}'].append(df_competitor[f'J{k}'].to_list()[j])
                    elif rd == 'Final' and judge_count == 3: #Champs Finals Rds
                        data['F1'].append(df_competitor['Judge'].to_list()[j])
                        data['F2'].append(df_competitor['J2'].to_list()[j])
                        data['F3'].append(df_competitor['J3'].to_list()[j])
                        for column in ['F4','F5']:
                            data[column].append('')
                    elif rd == 'Final' and judge_count == 1: #Honors/Merit/Consolation Finals Rds
                        data['F1'].append(df_competitor['Judge'].to_list()[j])
                        for column in ['F2','F3','F4','F5']:
                            data[column].append('')
                    elif rd == 'Final' and judge_count == 2:  # Districts Finals
                        data['F1'].append(df_competitor['Judge'].to_list()[j])
                        data['F2'].append(df_competitor['J2'].to_list()[j])
                        for column in ['F3','F4','F5']:
                            data[column].append('')
                    elif rd == 'Semifinal':
                        data['S1'].append(df_competitor['Judge'].to_list()[j])
                        data['S2'].append(df_competitor['J2'].to_list()[j])
                        data['S3'].append(df_competitor['J3'].to_list()[j])
                except ValueError:
                    if rd == 'Final':
                        for column in ['F1','F2','F3','F4','F5']:
                            data[column].append('')
                    elif rd == 'Semifinal':
                        for column in ['S1','S2','S3']:
                            data[column].append('')
                    elif rd == '3' and sum(df_competitor['JudgeCount'].to_list()[0:2]) < 3:
                        data['J3'].append('')
    judges = pd.DataFrame(data)
    sections = pd.DataFrame(sections)
    sizes = pd.DataFrame(sizes)
    return judges, sections, sizes


def append_section_data_to_results(df_results, df_sections):
    judges, sections, sizes = create_judge_round_data(df_results, df_sections)
    df_add = pd.concat([judges, sections, sizes], axis=1)
    df = pd.concat([df_results, df_add], axis=1)
    return df


def update_columns(df_results, df):
    columns = df_results.columns
    columns = columns.to_list() + SC_COLS + SZ_COLS + J_COLS + JF_COLS + JS_COLS
    df.columns = columns
    return df


def to_entries(df_results, df_sections):
    df_sections = create_sections_by_entry_sheet(df_results, df_sections)
    df = append_section_data_to_results(df_results, df_sections)
    df = update_columns(df_results, df)
    df.to_excel(ROOT + r'\Results by Entry.xlsx', index=False)
    return df
