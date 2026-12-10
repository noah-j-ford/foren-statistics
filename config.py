# Base pipeline settings
YEAR = '25-26'
MOST_RECENT_TOURNAMENT = 'A4'
NO_OID_FLAG = False
SAVE_H2H_PRELIM_SHEETS = True

# Paths
BASE_DIR = r"C:\Users\noahj\Desktop\Forensics"
ROOT = BASE_DIR + rf"\{YEAR}"
NAME_CORRECTIONS_PATH = BASE_DIR + r"\Code\Standardization.xlsx"
TIMINGS_PATH = BASE_DIR + r"\Code\foren-statistics\reports\timings.json"

# Elo settings
K_VALUE = 100
D_VALUE = 500
EXP = 1
BASE_RATING = 1000

# Tournament info
TOURNAMENTS = {
    '26-27': {
        'PLVS':1, 'OBVH':2, 'MS':3, 'Pius X':4, 'Norris':5, 'LH':6, 'PLVH':7, 'LSE':8,
        'Fre':9, 'GE':10, 'RC':11, 'SFL':12, 'EHS':13, 'LSW':14, 'LNE':15, 'MW':16,
        'BW':17, 'LNS':18, 'Marian':19, 'MN':20, 'LE':21, 
        'NQ_N':22, 'NQ_N DX':23, 'NQ_S':24, 'NQ_S DX':25, 
        'A1':26, 'A2':27, 'A3':28, 'A4':29,
    },

    '25-26': {
        'OBVH':1, 'PLVS':2, 'MS':3, 'Pius X':4, 'Norris':5, 'LH':6, 'PLVH':7, 'LSE':8,
        'Fre':9, 'GE':10, 'RC':11, 'SFL':12, 'EHS':13, 'LSW':14, 'LNE':15, 'MW':16,
        'BW':17, 'LNS':18, 'Marian':19, 'MN':20, 'LE':21, 
        'NQ_N':22, 'NQ_N DX':23, 'NQ_S':24, 'NQ_S DX':25, 
        'A1':26, 'A2':27, 'A3':28, 'A4':29,
    },

    '25-26/Novice': {
        'MN Novice':1, 'MW GOLD':2, 'PLVS':3, 'Pius X':4, 'Bryan GOLD':5, 'LH':6,
        'MS GOLD':7, '__ GOLD':8,
    },

    '24-25': {
        'PLVS':1, 'OBVH':2, 'MS':3, 'Pius X':4, 'LNK':5, 'Norr':6, 'LH':7, 'LSE':8,
        'Fre':9, 'EHS':10, 'LSW':11, 'LNE':12, 'MW':13,
        'BW':14, 'LNS':15, 'Marian':16, 'MN':17, 'LE':18,
        'NQ_N':19, 'NQ_S':20, 'A1':21, 'A2':22, 'A3':23, 'A4':24,
    },

    '23-24':{
        'BW':1, 'PLVH':2, 'MS':3, 'Pius X':4, 'Norr':5,
        'PLVS':6, 'LH':7, 'Creighton Prep':8, 'LSE':9,
        'Doane':10, 'Westside':11, 'RC':12, 'EHS':13, 'LSW':14, 'LNE':15, 'MW':16,
        'LNS':17, 'Marian':18, 'MN':19, 'LE':20,
        'NQ_N':21, 'NQ_S':22, 'A1':23, 'A4':24,
    },
}

NO_JUDGE_SHEETS = ["SFL", "NQ_N", "NQ_N DX", "NQ_S", "NQ_S DX", "A3", "A4"]
NE_NORTH_SCHOOLS = ['MN', 'LSW', 'MW', 'Norf', 'Fre', 'OBVH', 'Scotus', 'Marian', 'Benn', 'MS']
NAT_QUALS_SHEETS = ['NQ_N', 'NQ_N DX', 'NQ_S', 'NQ_S DX']
NON_NIETOC_TOURNAMENTS = ['GE', 'EHS']

# Program constants
EVENT_LIST = ['DI', 'DUO', 'ENT', 'EXT', 'HI', 'IMP', 'INF', 'OID', 'OO', 'POE', 'POI']
ROUND_NAMES = ['1', '2', '3', 'Final', 'Semifinal']
NIETOC_EVENTS = ['DI', 'DUO', 'EXT', 'HI', 'INF', 'OO', 'POI', 'IX', 'DX', 'USX']

# Columns
P_COLS = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']
F_COLS = ['F1', 'F2', 'F3', 'F4', 'F5']
S_COLS = ['S1', 'S2', 'S3']
RK_COLS = P_COLS + F_COLS + S_COLS
NS_COLS = ['1s', '2s', '3s', '4s', '5s', '6s']
NP_COLS = ['1%', '2%', '3%', '4%', '5%', '6%']

J_COLS = ['J1', 'J2', 'J3', 'J4', 'J5', 'J6']
JC_COLS = ['JC1', 'JC2', 'JC3', 'JC4', 'JC5', 'JC6']
JF_COLS = ['JF1', 'JF2', 'JF3', 'JF4', 'JF5']
JS_COLS = ['JS1', 'JS2', 'JS3']
SP_COLS = ['Sp1', 'Sp2', 'Sp3', 'Sp4', 'Sp5', 'Sp6', 'Sp7', 'Sp8']
SC_COLS = ['Sc1', 'Sc2', 'Sc3', 'ScF', 'ScS']
SZ_COLS = ['Sz1', 'Sz2', 'Sz3', 'SzF', 'SzS']

JUDGE_COLS = ['Competitor', 'CumeP', 'CumeF', 'PrelimResult', 'FinalResult'] + RK_COLS
H2H_COLS = ['Competitor', 'Tournament', 'Event', 'Code'] + P_COLS[:3] + F_COLS + S_COLS + SC_COLS
H2H_SHEETS = ['WinPct', 'Net', 'Meetings', 'Wins']
ELO_COLS = ['Event', 'Competitor', 'Tm', 'ELO', 'Ballots', 'AvgRk', 'AvgChampsRk', 'Up%', 'Break%']
DEPTH_COLS = ['Event', 'Competitor', 'Champs%', 'AvgRk', 'AvgChampsPlacement', 'TournamentTotal',
              'BreakTotal', 'ChampsTotal', 'Ballots'] + NS_COLS

EDG_META = ['Code', 'Competitor', 'Team']
EDG_FINALS = ['CumeF','RecipsF','FinalResult', 'Event','Tournament','Break']
EDG_COLS = EDG_META + F_COLS + ['CumeT', 'RecipsT'] + EDG_FINALS
EDG_COLS_B = EDG_META + F_COLS + EDG_FINALS
EDG_COLS_C = EDG_META + F_COLS[:3] + EDG_FINALS
EDG_FSTATS = F_COLS + ['CumeF', 'RecipsF', 'FinalResult', 'CumeT', 'RecipsT']
EDG_SSTATS = S_COLS + ['CumeS', 'RecipsS', 'CumeST', 'RecipsST', 'SemiSec', 'SemiRdRk', 'SemiResult']
