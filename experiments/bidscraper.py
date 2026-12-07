import pandas as pd
import time
import re
from standardization import Standardizer
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from io import StringIO
import os 

search_terms = ['Millard', 'Omaha', 'Lincoln', 'Fremont', 'Elkhorn', 'Norris', 'Bellevue',
    'Raymond Central', 'Papillion', 'Douglas County West', 'Gretna', 'Papio', 'Kearney', 
    'Grand Island', 'Bennington', 'Norfolk',]

def initialize_browser():
    browser = webdriver.Chrome()  # Optional argument, if not specified will search path.
    browser.set_window_size(1200, 1000)
    return browser

def wait_until_page_loads(browser):
    try:
        # element = WebDriverWait(browser, 10).until(
        #     EC.presence_of_element_located((By.ID, '//*[@id="create_tables_length"]/label/select'))
        # )
        element = WebDriverWait(browser, 10).until(
            EC.presence_of_element_located((By.ID, '//*[@id="create_tables_filter"]/label/span/input'))
        )
    except TimeoutException:
        print("Loading took longer than 10 seconds")
    return browser

def show_all_entries(browser):
    # Click Show __ entries box
    browser.find_element(By.XPATH, '//*[@id="create_tables_length"]/label/select').click()
    browser.find_element(By.XPATH, '//*[@id="create_tables_length"]/label/select').send_keys('A')

def create_bids_spreadsheet(browser):
    df_bids = pd.DataFrame()
    for term in search_terms:
        browser.find_element(By.XPATH, '//*[@id="create_tables_filter"]/label/span/input').clear()
        browser.find_element(By.XPATH, '//*[@id="create_tables_filter"]/label/span/input').send_keys(term)
        table = browser.find_element(By.XPATH, '//*[@id="create_tables_wrapper"]/div[3]')
        table_html = table.get_attribute('outerHTML')
        df_tables = pd.read_html(StringIO(table_html))
        for df_table in df_tables:
            df_bids = pd.concat([df_bids, df_table], axis=0)
    return df_bids

def standardize_names(df):
    std = Standardizer()
    df['Event'] = df['Event'].apply(std.standardize_event_name)
    df['Tm'] = df['Tm'].apply(std.standardize_school_name)
    df['Competitor'] = df.Competitor.apply(lambda x: ', ' .join(sorted(re.split(' and |, | & ',x)))).replace(' , ',', ')
    df['Competitor'] = df['Competitor'].apply(std.standardize_name)
    return df

def clean_nietoc_finalists_text(df):
    terms = [' OA', ' OB', ' OC', ' OD', ' OE', ' OF', ' OG', ' OH', ' OI', ' OJ',
             ' QA', ' QB', ' QC',' QD', ' QE',
             ' SA F', ' SB F', #if you don't include F with the semis, it will delete everybody whose last name starts with F. You would become Noah ord. 
             ' SA',' SB',
             ]
    for term in terms:
        df['Competitor'] = df['Competitor'].str.replace(term, '')
    df['Competitor'] = df['Competitor'].str.strip()
    return df
    

def process_df_bids(df):
    df.rename({'TOURNAMENT':'Tournament',
              'CONTEST DATE':'Date',
              'EVENT':'Event',
              'CONTESTANT NAME(S)':'Competitor',
              'CONTESTANT SCHOOL':'Tm',
              'PLACE':'Place',
              },
              axis=1, inplace=True)
    df = clean_nietoc_finalists_text(df)
    df = standardize_names(df)
    df = df[df['Tournament'] != 'No matching records found']
    df = df[df['Event'] != 'POE']
    df = df[df['Event'] != 'DUET'] 
    
    drops = ['Bellevue', 'Bellevue High School']
    for drop in drops:
        df = df[df['Tm'] != drop]
    
    df.drop_duplicates(inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df

def process_grouped_df(df):
    data = {'Tm':[], 'Event':[], 'Competitor':[], 'Bids':[], }
    gf = df.groupby(['Event', 'Competitor'])
    for g in gf:
        data['Event'].append(g[0][0])
        data['Competitor'].append(g[0][1])
        # if len(g[1]) > 8:
        #     input(f"Ayo. Check {g[0]}")
        data['Bids'].append(len(g[1]))
        data['Tm'].append(g[1]['Tm'].to_list()[0])
    final_df = pd.DataFrame(data)
    return final_df

def process_data(df_raw):
    df_bids = process_df_bids(df_raw)
    df_bids.sort_values(['Tm','Event','Competitor'], inplace=True)

    df = process_grouped_df(df_bids)
    df.sort_values(['Tm','Event','Bids'], ascending=[True, True, False], inplace=True)
    df.to_excel(r'C:\Users\noahj\Desktop\Forensics\26-27\Bids (All).xlsx', index=False)

def scrape_nietoc_bids():
    browser = initialize_browser()
    browser.get("https://nietoc.org/qualifying-tournament-results/")
    # browser = wait_until_page_loads(browser)
    time.sleep(3)  # 60s
    show_all_entries(browser)
    time.sleep(60)
    df_raw = create_bids_spreadsheet(browser)
    process_data(df_raw)
    browser.close()
    
scrape_nietoc_bids()

# data = {'Event':[], 'Competitor':[], 'Bids':[], 'Tm':[]}
# gf = df_bids.groupby(['Event', 'Competitor'])
# for g in gf:
#     data['Event'].append(g[0][0])
#     data['Competitor'].append(g[0][1])
#     if len(g[1]) > 8:
#         input(f"Ayo. Check {g[0]}")
#     data['Bids'].append(len(g[1]))
#     data['Tm'].append(g[1]['Tm'].to_list()[0])
# final_df = pd.DataFrame(data)
# %%
schools = [
    'Millard North', 'Millard West', 'Millard South',
    'Bellevue West', 'Bellevue East',
    'Lincoln East', 'Lincoln Southwest', 'Lincoln Southeast', 'Lincoln Northeast', 
        'Lincoln High', 'Lincoln North Star', 'Pius X',
    'Raymond Central', 'Norris', 'Papillion', 'Fremont', 'Douglas County West',
    'Omaha Duchesne Academy', 'Omaha Buena Vista High School', 'Omaha Skutt Catholic', 
        'Omaha Brownell Talbot',
    'Elkhorn South Speech',
    'Siouxland Christian', 'Brandon Valley', "O'Gorman",
    ]

tournaments = [
    'NIETOC',
    'Voice of the Vista',
    'Papio South Titan Takeoff',
    'Norris',
    'Squashfest at Millard South',
    'Pius X Turkey Talk',
    'Papillion-La Vista: Monarch Royal Invitational',
    'Capital City Classic (Nebraska)',
    'Lincoln Southeast (Holiday Joust)',
    'Lincoln High School - Silver Bowl',
    'Fremont Tiger Talk',
    'Lincoln Southwest Silver Talon',
    'Raymond Central',
    ]




# %%
import requests
from bs4 import BeautifulSoup
def get_soup(url):
    page = requests.get(url)
    soup = BeautifulSoup(page.text, 'html.parser')
    return soup

soup = get_soup("https://nietoc.org/qualifying-tournament-results/")
table = soup.find('table', {'class': 'bluetable'})