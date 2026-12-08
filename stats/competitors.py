"""
Uses:
    - Proto-Results by Entry    
Creates:
    - Stats by Competitor.xlsx
"""

import re
import warnings
import pandas as pd
import numpy as np
from standardization import Standardizer
from config import ROOT, NIETOC_EVENTS, NON_NIETOC_TOURNAMENTS
import utils as util
from formatting import write_sheet
from reports.timing import progress
warnings.filterwarnings('ignore')
std = Standardizer()


def calculate_entry_sizes(df):
    df['EntrySize'] = df.groupby(['Tournament', 'Event'])['Event'].transform('size')
    return df


def calculate_earned_nietoc_bids(df):
    bid_level = df['EntrySize'].apply(util.get_nietoc_bid_level)
    earned_bid = (
        df['Event'].isin(NIETOC_EVENTS)
        & ~df['Tournament'].isin(NON_NIETOC_TOURNAMENTS)
        & (df['FinalResult'] <= bid_level)
    )
    df['Bid'] = earned_bid.astype(int)
    return df


def sort_competitors_by_tournament(df):
    return df.sort_values(['Tournament', 'Competitor'], kind='stable')


def _summarize_competitor(c):
    tourn_total = c['TournamentTotal']
    bid_total = c['Bids']
    ranks = c['Prelims Ranks']
    n_ranks = len(ranks)

    counts = {f'{j}s': ranks.count(j) for j in range(1, 6)}
    counts['6s'] = ranks.count(6) + ranks.count(7) + ranks.count(8)
    ballots = sum(counts.values())

    pcts = {
        f'{j}%': round(counts[f'{j}s'] / n_ranks * 100, 2) if n_ranks else 0
        for j in range(1, 7)
    }
    pcts['Up%'] = pcts['1%'] + pcts['2%'] + pcts['3%']

    summary = {
        'TournamentTotal': tourn_total,
        'Bids': bid_total,
        'BreakTotal': c['BreakTotal'],
        'ChampsTotal': c['ChampsTotal'],
        'Break%': round(c['BreakTotal'] / tourn_total * 100, 2),
        'Champs%': round(c['ChampsTotal'] / tourn_total * 100, 2),
        'AvgRk': round(np.mean(ranks), 3) if n_ranks else np.nan,
        'AvgChampsRk': round(np.mean(c['Finals Ranks']), 3) if c['Finals Ranks'] else np.nan,
        'AvgChampsPlacement': (
            round(np.mean(c['ChampsPlacementList']), 3) if c['ChampsPlacementList'] else np.nan
        ),
        'Ballots': ballots,
    }
    summary.update(counts)
    summary.update(pcts)
    return summary


def collect_ranks(c, row, cols, rd):
    for col in cols:
        if pd.notna(row[col]):
            c[f'{rd} Ranks'].append(int(row[col]))
    return c


def get_competitor_stats_by_event(df):
    df = df.sort_values(['Event', 'INDEX'], ascending=[True, False]).copy()
    prelim_cols = [col for col in ['P1', 'P2', 'P3', 'P4', 'P5', 'P6'] if col in df.columns]
    final_cols = [col for col in ['F1', 'F2', 'F3', 'F4', 'F5'] if col in df.columns]
    frames = []
    for _, df_event in df.groupby('Event', sort=False):
        history = {}
        stat_rows = []
        for _, row in df_event.iterrows():
            comp = row['Competitor']
            if comp not in history:
                history[comp] = {
                    'TournamentTotal': 0,
                    'Bids': 0,
                    'BreakTotal': 0,
                    'ChampsTotal': 0,
                    'Prelims Ranks': [],
                    'Finals Ranks': [],
                    'ChampsPlacementList': [],
                }
            c = history[comp]
            c['TournamentTotal'] += 1
            c['Bids'] += row['Bid']
            c = collect_ranks(c, row, prelim_cols, 'Prelims')
            if row['Break'] >= 1:
                c['BreakTotal'] += 1
                if row['Break'] == 1:
                    c['ChampsTotal'] += 1
                    c['ChampsPlacementList'].append(row['Champs_Rd_Rk'])
                    c = collect_ranks(c, row, final_cols, 'Finals')
            stat_rows.append(_summarize_competitor(c))
        df_stats = pd.DataFrame(stat_rows, index=df_event.index)
        frames.append(pd.concat([df_event, df_stats], axis=1))
    return pd.concat(frames, axis=0)


def create_champs_placement_for_depthchart(df):
    df['Champs_Rd_Rk'] = df['Final_Rd_Rk'].where(df['Break'] == 1)
    return df


def save_results_by_entry(df):
    # !!! Need to adjust column widths for F4, F5 (maybe?)
    with pd.ExcelWriter(ROOT + r'\Results by Entry.xlsx', engine='xlsxwriter') as writer:
        write_sheet(writer, df, 'Results', layout="results_by_entry", index=False)


def get_expanded_stats(df):
    #Takes DUO/OID and sorts members alphabetically, reduces into comma-separated lists
    df['Competitor'] = df.Competitor.apply(
        lambda x: ', ' .join(
            sorted(re.split(' and |, ',x))
            )
        ).replace(' , ',', ')
    #Standardize capitalization
    df['Competitor'] = df['Competitor'].str.title()  # !!! This kills Mc names!
    #Standardize Competitor Names  (including OIDs)
    df['Competitor'] = df['Competitor'].apply(std.standardize_name)
    
    #Clean school names, Districts, Class
    df['Tm'] = df['Tm'].apply(std.standardize_school_name)
    df['Class'] = df['Tm'].map(std.classes)
    df['District'] = df['Tm'].map(std.districts)
    
    df = (
        df
        .pipe(create_champs_placement_for_depthchart)
        .pipe(calculate_entry_sizes)
        .pipe(calculate_earned_nietoc_bids)
        .pipe(sort_competitors_by_tournament)
        .pipe(get_competitor_stats_by_event)
    )

    stat_order = [
        'INDEX', 'Tournament', 'Event', 'Code', 'Tm', 'District', 'Class', 'Competitor', 'P1', 'P2', 
        'P3', 'Cume_P', 'OppAvgRk', 'Recips_P', 'PrelimResult', 'F1', 'F2', 'F3', 'Cume_F', 
        'Recips_F', 'Final_Rd_Rk', 'Champs_Rd_Rk', 'FinalResult', 'Break', 'Bid',
        'EntrySize', 'OppBeat', 'Ballots', 'AvgRk', 'AvgChampsRk', 'Break%', 'Champs%',
        'Up%', '1%', '2%', '3%', '4%', '5%', '6%', '1s', '2s', '3s', '4s', '5s', '6s',
        'TournamentTotal', 'BreakTotal', 'ChampsTotal',
        'AvgChampsPlacement', 'Bids', 'P4', 'P5', 'P6',
        'F4', 'F5', 'S1', 'S2', 'S3', 'Cume_S', 'Recips_S', 'Semi_Rd_Rk', 'Cume_ST', 'Recips_ST',
        'SemiResult', 'Semi_Sec', 'Cume_TOTAL', 'Recips_TOTAL',
        ]
    return df.reindex(columns=stat_order)


def get_competitor_stats_and_scores(df):
    #Drop single tournament stats
    df.drop(['Code', 'Tournament', 'EntrySize', 'Break', 'Bid', 'OppBeat', 'OppAvgRk', 'Semi_Sec',
             'P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'F1', 'F2', 'F3', 'F4', 'F5', 'S1', 'S2', 'S3', 
             'Cume_P', 'Cume_F', 'Cume_S', 'Cume_ST', 'Cume_TOTAL', 
             'Recips_P', 'Recips_F', 'Recips_S', 'Recips_ST', 'Recips_TOTAL',
             'PrelimResult', 'FinalResult', 'SemiResult',
             'Final_Rd_Rk', 'Champs_Rd_Rk', 'Semi_Rd_Rk',
             ],
            axis=1, inplace=True)
    columns = df.columns.to_list()
    df_competitors = pd.DataFrame()
    for (event_name, competitor_name), df_competitor in progress(df.groupby(['Event',
                                                                             'Competitor'])):
        df_competitor.sort_values(by=['INDEX'], inplace=True)
        df_temp = pd.DataFrame(df_competitor.iloc[0].values.reshape(1, len(
            df_competitor.columns)))
        df_competitors = pd.concat([df_competitors, df_temp], axis=0)
    df_competitors.columns = columns
    df_competitors.reset_index(drop=True, inplace=True)
    
    df_competitors = util.calculate_depth_points(df_competitors)
    df_competitors['Depth Points'] = round(df_competitors['Depth Points'])
    df_competitors.rename({'Depth Points':'DepthPts'}, axis=1, inplace=True)
    df_competitors.drop(['INDEX'], axis=1, inplace=True)
    return df_competitors


def create_stats_by_competitor(df):
    df = get_expanded_stats(df)
    save_results_by_entry(df)
    df = get_competitor_stats_and_scores(df)
    df.to_excel(ROOT + r'\Stats by Competitor.xlsx', index=False) 
    return df
