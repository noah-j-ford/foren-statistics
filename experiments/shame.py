from pathlib import Path
from datetime import date
import pandas as pd
from config import ROOT
import utils as util

TIME_LIMITS = {
    'IMP':5, 'N-IMP':5,
    'EXT':7, 'N-EXT':7,
    'ENT':8, 'N-ENT':8, 'POE':8, 'N-POE':8, 
    'DI':10, 'N-DI':10, 'HI':10, 'N-HI':10, 'POI':10, 'N-POI':10,
    'INF':10, 'N-INF':10, 'OO':10, 'N-OO':10,
    'DUO':10, 'N-DUO':10,'Duet':10,
    'OID':10
}

_FOLDER_PATH = Path(ROOT + r"\Ballots")
_OVER_THRESHOLD = 30  # seconds over time limit to be "naughty"
_UNDER_THRESHOLD = 60  # seconds beneath time limit to be "naughty"
_DROP_COLS = ['Section', 'Spkr Pos.', 'Speaker Code', 'Team', 'Judge Code', 'Judge']
_STAT_COLS = ['Competitor', 'Event', 'Total OT', 'Average Time', 'O/U', 'Range']
_TEAM_STRINGS = ['MN', 'Millard North']

def load_files():
    frames = []
    for file in _FOLDER_PATH.iterdir():
        frames.append(pd.read_excel(file))
    return pd.concat(frames, axis=0)


def filter_to_team(df):
    return df[df['Team'].isin(_TEAM_STRINGS)]


def initialize_times_table():
    df = load_files()
    return (
        df
        .pipe(filter_to_team)
        .drop(columns=_DROP_COLS)
        .sort_values(['Entry', 'Event', 'Rd', 'Seconds'])
        .drop_duplicates(subset=['Entry', 'Event', 'Rd'], keep='first')
    )

def get_time_range(df):
    return df['Seconds'].max() - df['Seconds'].min()


def filter_novices(df, drop: bool = False):
    if drop:
        return df[~df['Event'].astype(str).str.startswith("N-")]
    return df[df['Event'].astype(str).str.startswith("N-")]
    


def filter_by_time(df: pd.DataFrame, sec: int, direction: str):
    return (df['Average Time'] <= sec/86400) & (df['O/U'] == direction.capitalize())


def create_shame_list(df):
    """Anyone who has gone over the grace period."""
    df = filter_novices(df, drop=True)
    df = df[df['Total OT'] != 0]
    df.sort_values(['Total OT'], ascending=False, inplace=True)
    return df.drop(columns=['Average Time', 'O/U', 'Range'])


def create_nice_list(df):
    df = filter_novices(df, drop=True)
    df = df[df['Total OT'] == 0]
    df = df[df['Average Time'] <= 30/86400]
    
    over_10s_long = (df['Average Time'] > 10/86400) & (df['O/U'] == 'Over')
    df = df[~over_10s_long]

    df.sort_values(['Average Time', 'Range'], inplace=True)
    return df.drop(columns=['Total OT'])


def create_novice_nice(df):
    df = filter_novices(df)
    over_1min_short = (df['Average Time'] >= 60/86400) & (df['O/U'] == 'Under')
    over_10s_long = (df['Average Time'] >= 10/86400) & (df['O/U'] == 'Over')
    df = df[~over_1min_short]
    df = df[~over_10s_long]
    
    df.sort_values(['Average Time'], ascending=False, inplace=True)
    return df.drop(columns=['Range', 'Total OT'])


def filter_naughty_list(df, for_novice: bool = False):
    if not for_novice:
        df = df[~df['Event'].astype(str).str.startswith("N-")]
    else:
        df = df[df['Event'].astype(str).str.startswith("N-")]

    # df = df[df['Average Time'] >= 60/86400]
    df = df[(~filter_by_time(df, 60, "Under")) | (~filter_by_time(df, 20, "Over"))]
    # df = df[~filter_by_time(df, 20, "Over")]
    
    df.sort_values(['Average Time'], ascending=False, inplace=True)
    return df.drop(columns=['Range'])


def calculate_total_overtime(df_entry, event: str) -> float:
    total_overtime = df_entry['Seconds'] - TIME_LIMITS[event]*60+30
    total_overtime = total_overtime.where(total_overtime >= 0, 0)
    return total_overtime.sum()/86400


def calculate_average_time_from_limit(df_entry, event: str) -> float:
    standardized_time = df_entry['Seconds']-TIME_LIMITS[event]*60
    avg_seconds_away = round(standardized_time.mean())
    return avg_seconds_away/86400
    
def update_overtime_data(data, event_name, competitor_name, df_entry):
    data['Competitor'].append(competitor_name)
    data['Event'].append(event_name)
    # total_time = df_entry['Seconds'].sum()
    # average_time = df_entry['Seconds'].mean()
    data['Total OT'].append(calculate_total_overtime(df_entry, event_name))
    avg_seconds_away = calculate_average_time_from_limit(df_entry, event_name)
    data['Average Time'].append(avg_seconds_away)
    data['O/U'].append("Over" if avg_seconds_away > 0 else "Under")
    data['Range'].append(get_time_range(df_entry)/86400)


def main():
    df = initialize_times_table()
    data = util.initialize_container(_STAT_COLS)
    for (event_name, competitor_name), df_entry in df.groupby(['Event', 'Entry']):
        update_overtime_data(data, event_name, competitor_name, df_entry)

    df_master = pd.DataFrame(data)
    df_shame = create_shame_list(df_master.copy())
    df_nice = create_nice_list(df_master.copy())
    df_naughty = filter_naughty_list(df_master.copy())
    df_novice_nice = create_novice_nice(df_master.copy())
    df_novice_naughty = filter_naughty_list(df_master.copy(), for_novice=True)
    with pd.ExcelWriter(ROOT + rf"\ShameList {date.today()}.xlsx", engine='xlsxwriter') as writer:
        df_master.to_excel(writer, sheet_name='Master', index=False)
        df_shame.to_excel(writer, sheet_name='Shame', index=False)
        df_nice.to_excel(writer, sheet_name='Nice', index=False)
        df_naughty.to_excel(writer, sheet_name='Naughty', index=False)
        df_novice_nice.to_excel(writer, sheet_name='Novice Nice', index=False)
        df_novice_naughty.to_excel(writer, sheet_name='Novice Naughty', index=False)

main()

# Rounds where rank was dropped

