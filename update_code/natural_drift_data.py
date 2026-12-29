"""Loaders for notebook 51: public non-security tables with a natural shift.

Every loader returns (X, y, events):
  X      : DataFrame of numeric features (categoricals as integer codes);
           split variables, the target, identifiers, dates and free text removed
  y      : binary task label (numpy int array), used only by the task-model
           localizers (aux-SHAP, dual, SHAP-profile shift, explanation shift)
  events : list of dicts {event, shift, pre, post}; pre/post are boolean masks
           over the rows of X. The pre side is the old population, the post
           side the new one.

Sources are OpenML (parquet; www.openml.org/s3 mirror as fallback), the UCI
repository and one GitHub repository (Rialto, Losing et al. 2016). Files are
cached in DATA_DIR on the first call. Fixed before any localizer was run;
see PREREG_51_natural_drift.md.
"""
from __future__ import annotations

import io
import json
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path('data_natural')
MAX_LEVELS = 50          # categorical columns with more levels are dropped
MAX_MISSING = 0.20       # columns with a larger missing share are dropped


def _get(url, timeout=600):
    req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
    return urllib.request.urlopen(req, timeout=timeout).read()


def _openml(did):
    cache = DATA_DIR / f'openml_{did}.parquet'
    if cache.exists():
        return pd.read_parquet(cache)
    desc = json.loads(_get(f'https://www.openml.org/api/v1/json/data/{did}', 60))['data_set_description']
    url = desc['parquet_url']
    try:
        raw = _get(url)
    except Exception:
        raw = _get(url.replace('https://data.openml.org/', 'https://www.openml.org/s3/'))
    df = pd.read_parquet(io.BytesIO(raw))
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache)
    return df


def _uci_zip(number, slug):
    cache = DATA_DIR / f'uci_{number}.zip'
    if not cache.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(_get(f'https://archive.ics.uci.edu/static/public/{number}/{slug}.zip'))
    return zipfile.ZipFile(cache)


def _codes(df, cols):
    """Categorical / string columns -> integer codes (missing stays missing).
    Columns with more than MAX_LEVELS levels are dropped."""
    out = df.copy()
    for c in cols:
        s = out[c].astype('string')
        if s.nunique(dropna=True) > MAX_LEVELS:
            out = out.drop(columns=c)
            continue
        cats = sorted(s.dropna().unique())
        out[c] = s.map({v: i for i, v in enumerate(cats)}).astype('float64')
    return out


def _nonnumeric(X):
    return [c for c in X.columns if not pd.api.types.is_numeric_dtype(X[c])]


def _finish(X, y, events):
    """Drop sparse columns, then rows with any missing value, then constant columns."""
    X = X.apply(pd.to_numeric, errors='coerce')
    X = X.loc[:, X.isna().mean() <= MAX_MISSING]
    ok = X.notna().all(1).to_numpy() & np.isfinite(X.to_numpy(float)).all(1)
    X = X[ok].reset_index(drop=True)
    y = np.asarray(y)[ok].astype(int)
    events = [{**e, 'pre': np.asarray(e['pre'])[ok], 'post': np.asarray(e['post'])[ok]} for e in events]
    X = X.loc[:, X.nunique() > 1].astype('float32')
    return X, y, events


def _largest_pairs(codes, n_pairs=2):
    """The 2*n_pairs most frequent codes, paired 1st->2nd, 3rd->4th."""
    top = pd.Series(codes).value_counts().index[:2 * n_pairs].tolist()
    return [(top[2 * i], top[2 * i + 1]) for i in range(n_pairs)]


# --------------------------------------------------------------------------- #
# datasets
# --------------------------------------------------------------------------- #
def acs_pubcov():
    """ACS PUMS 2018 public-coverage task (folktables), OpenML 43140.
    Spatial shift: largest state -> second largest; third -> fourth."""
    df = _openml(43140)
    st = df['ST'].to_numpy()
    ev = [{'event': f'state {a}->{b}', 'shift': 'spatial', 'pre': st == a, 'post': st == b}
          for a, b in _largest_pairs(st)]
    return _finish(df.drop(columns=['ST', 'PUBCOV']), df['PUBCOV'].astype(int), ev)


def covertype():
    """Forest cover type, OpenML 1596. Spatial shift between wilderness areas
    (Rawah -> Comanche Peak, Neota -> Cache la Poudre). Task: lodgepole pine."""
    df = _openml(1596)
    w = {k: df[f'Wilderness_Area{k}'].astype(int).to_numpy() == 1 for k in range(1, 5)}
    ev = [{'event': 'area 1->3', 'shift': 'spatial', 'pre': w[1], 'post': w[3]},
          {'event': 'area 2->4', 'shift': 'spatial', 'pre': w[2], 'post': w[4]}]
    X = df.drop(columns=[f'Wilderness_Area{k}' for k in range(1, 5)] + ['class'])
    return _finish(_codes(X, _nonnumeric(X)), (df['class'].astype(str) == '2').astype(int), ev)


def diabetes130():
    """Diabetes 130-US hospitals 1999-2008, OpenML 4541. First encounter per
    patient. Population shift by admission source: emergency room -> physician
    referral. Task: readmitted (any)."""
    df = _openml(4541).drop_duplicates('patient_nbr', keep='first')
    src = df['admission_source_id'].to_numpy()
    ev = [{'event': 'emergency->referral', 'shift': 'population', 'pre': src == 7, 'post': src == 1}]
    y = (df['readmitted'].astype(str) != 'NO').astype(int)
    X = df.drop(columns=['encounter_id', 'patient_nbr', 'admission_source_id', 'readmitted',
                         'diag_1', 'diag_2', 'diag_3', 'weight'])
    cat = _nonnumeric(X)
    return _finish(_codes(X, cat), y, ev)


def online_news():
    """Mashable online news popularity, OpenML 4545. Temporal shift: older half
    of the articles -> newer half (timedelta = days before acquisition).
    Task: shares >= 1400 (the median)."""
    df = _openml(4545)
    t = df['timedelta'].to_numpy(float)
    med = np.median(t)
    ev = [{'event': 'older->newer', 'shift': 'temporal', 'pre': t > med, 'post': t <= med}]
    return _finish(df.drop(columns=['url', 'timedelta', 'shares']), (df['shares'] >= 1400).astype(int), ev)


def census_kdd():
    """Census-Income (KDD) 1994/1995 CPS, OpenML 4535. Temporal shift
    1994 -> 1995 (V41). V25 is the survey weight and is dropped. V26-V30
    (migration items) are '?' in every 1995 row and V16 takes one value in
    every 1994 row: coding changes between survey years, not drift, so they
    are dropped. Task: income."""
    df = _openml(4535)
    yr = df['V41'].astype(int).to_numpy()
    ev = [{'event': '1994->1995', 'shift': 'temporal', 'pre': yr == 94, 'post': yr == 95}]
    y = df['V42'].astype(str).str.contains('50000+', regex=False).astype(int)
    X = df.drop(columns=['V41', 'V42', 'V25', 'V16', 'V26', 'V27', 'V28', 'V29', 'V30'])
    cat = _nonnumeric(X)
    return _finish(_codes(X, cat), y, ev)


def fars():
    """US Fatality Analysis Reporting System, OpenML 40672. Spatial shift between
    states: the two most frequent state codes -> the third and fourth (single
    state pairs leave too few distinct rows for the notebook-31B role split once
    duplicates are removed). Task: fatal injury (class 4 in the OpenML coding)."""
    df = _openml(40672)
    st = df['CASE_STATE'].to_numpy()
    top = pd.Series(st).value_counts().index[:4].tolist()
    ev = [{'event': f'states {top[0]},{top[1]}->{top[2]},{top[3]}', 'shift': 'spatial',
           'pre': np.isin(st, top[:2]), 'post': np.isin(st, top[2:])}]
    y = (df['class'].astype(str) == '4').astype(int)
    X = df.drop(columns=['CASE_STATE', 'class'])
    cat = _nonnumeric(X)
    return _finish(_codes(X, cat), y, ev)


def bank_marketing():
    """Portuguese bank telemarketing May 2008 - Nov 2010 (bank-additional-full,
    UCI 222), rows in time order. Temporal shift: first half -> second half.
    Task: subscribed."""
    z = _uci_zip(222, 'bank+marketing')
    inner = zipfile.ZipFile(io.BytesIO(z.read('bank-additional.zip')))
    df = pd.read_csv(inner.open('bank-additional/bank-additional-full.csv'), sep=';')
    n = len(df); idx = np.arange(n)
    ev = [{'event': 'first half->second half', 'shift': 'temporal', 'pre': idx < n // 2, 'post': idx >= n // 2}]
    y = (df['y'] == 'yes').astype(int)
    X = df.drop(columns=['y'])
    cat = _nonnumeric(X)
    return _finish(_codes(X, cat), y, ev)


def kick():
    """Carvana used-car auctions 2009-2010, OpenML 41162. Temporal shift: earlier
    half of purchase dates -> later half. Task: bad buy."""
    df = _openml(41162)
    t = df['PurchDate'].to_numpy(float)
    med = np.median(t)
    ev = [{'event': 'earlier->later', 'shift': 'temporal', 'pre': t <= med, 'post': t > med}]
    y = df['IsBadBuy'].astype(int)
    X = df.drop(columns=['IsBadBuy', 'PurchDate', 'PRIMEUNIT', 'AUCGUART'])
    cat = _nonnumeric(X)
    return _finish(_codes(X, cat), y, ev)


def road_safety():
    """UK road accidents 2015 (DfT STATS19), OpenML 42803; first record per
    accident. Spatial shift London (Metropolitan Police) -> Scotland (police
    forces 91-98); temporal shift January-June -> July-December.
    Task: fatal or serious accident."""
    df = _openml(42803).dropna(subset=['Police_Force', 'Date', 'Accident_Severity'])
    df = df.drop_duplicates('Accident_Index', keep='first')
    pf = df['Police_Force'].to_numpy()
    month = pd.to_datetime(df['Date'], format='%d/%m/%Y').dt.month.to_numpy()
    ev = [{'event': 'London->Scotland', 'shift': 'spatial', 'pre': pf == 1, 'post': pf >= 91},
          {'event': 'Jan-Jun->Jul-Dec', 'shift': 'temporal', 'pre': month <= 6, 'post': month >= 7}]
    y = (df['Accident_Severity'] <= 2).astype(int)
    drop = ['Accident_Index', 'Date', 'Time', 'Police_Force', 'Accident_Severity', 'Casualty_Severity',
            'Local_Authority_(District)', 'Local_Authority_(Highway)', 'LSOA_of_Accident_Location',
            'Location_Easting_OSGR', 'Location_Northing_OSGR', 'Longitude', 'Latitude',
            '1st_Road_Number', '2nd_Road_Number', 'Sex_of_Driver']
    X = df.drop(columns=drop)
    cat = _nonnumeric(X)
    return _finish(_codes(X, cat), y, ev)


def rialto():
    """Rialto bridge timelapse (Losing et al. 2016): colour histograms of image
    patches over 20 consecutive days, rows in time order. Temporal shifts:
    days 1-5 -> 6-10 and days 11-15 -> 16-20. Task: building classes 0-4."""
    base = 'https://raw.githubusercontent.com/vlosing/driftDatasets/master/realWorld/rialto/'
    cache = DATA_DIR / 'rialto.parquet'
    if not cache.exists():
        X = pd.read_csv(io.BytesIO(_get(base + 'rialto.data')), sep=r'\s+', header=None)
        lab = pd.read_csv(io.BytesIO(_get(base + 'rialto.labels')), header=None)[0]
        X.columns = [f'h{j}' for j in range(X.shape[1])]
        X['label'] = lab.to_numpy()
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        X.to_parquet(cache)
    df = pd.read_parquet(cache)
    n = len(df); q = (np.arange(n) * 4) // n          # four consecutive blocks of five days
    ev = [{'event': 'days 1-5->6-10', 'shift': 'temporal', 'pre': q == 0, 'post': q == 1},
          {'event': 'days 11-15->16-20', 'shift': 'temporal', 'pre': q == 2, 'post': q == 3}]
    return _finish(df.drop(columns=['label']), (df['label'] < 5).astype(int), ev)


def dota2():
    """Dota 2 match results (UCI 367): game mode, type and 113 hero picks.
    Spatial shift between server regions: cluster ids 151-156 -> 221-232.
    Task: team 1 wins."""
    z = _uci_zip(367, 'dota2+games+results')
    df = pd.read_csv(z.open('dota2Train.csv'), header=None)
    cl = df[1].to_numpy()
    ev = [{'event': 'cluster 151-156->221-232', 'shift': 'spatial',
           'pre': (cl >= 151) & (cl <= 156), 'post': (cl >= 221) & (cl <= 232)}]
    y = (df[0] == 1).astype(int)
    X = df.drop(columns=[0, 1]); X.columns = ['game_mode', 'game_type'] + [f'hero{j}' for j in range(1, X.shape[1] - 1)]
    return _finish(X, y, ev)


def appliances():
    """Appliances energy use in a low-energy house, Jan-May 2016 (UCI 374),
    10-minute readings in time order. Temporal shift: first half -> second
    half. Task: appliance use above the median. rv1/rv2 are the authors'
    random columns and are kept."""
    z = _uci_zip(374, 'appliances+energy+prediction')
    df = pd.read_csv(z.open('energydata_complete.csv'))
    n = len(df); idx = np.arange(n)
    ev = [{'event': 'first half->second half', 'shift': 'temporal', 'pre': idx < n // 2, 'post': idx >= n // 2}]
    y = (df['Appliances'] > df['Appliances'].median()).astype(int)
    return _finish(df.drop(columns=['date', 'Appliances']), y, ev)


def nyc_taxi():
    """NYC green taxi trips, December 2016, OpenML 42729. Temporal shift:
    pickups on days 1-15 -> days 16-31. Task: any tip."""
    df = _openml(42729)
    day = df['lpep_pickup_datetime_day'].to_numpy()
    ev = [{'event': 'days 1-15->16-31', 'shift': 'temporal', 'pre': day <= 15, 'post': day >= 16}]
    y = (df['tip_amount'] > 0).astype(int)
    X = df.drop(columns=['tip_amount', 'lpep_pickup_datetime_day', 'lpep_dropoff_datetime_day',
                         'PULocationID', 'DOLocationID'])
    cat = _nonnumeric(X)
    return _finish(_codes(X, cat), y, ev)


def house_sales():
    """King County house sales May 2014 - May 2015, OpenML 42731. Temporal shift
    2014 -> 2015 sales. Task: price above the median."""
    df = _openml(42731)
    yr = df['date_year'].to_numpy()
    ev = [{'event': '2014->2015', 'shift': 'temporal', 'pre': yr == 2014, 'post': yr == 2015}]
    y = (df['price'] > df['price'].median()).astype(int)
    X = df.drop(columns=['id', 'price', 'date_year', 'date_month', 'date_day', 'zipcode'])
    return _finish(X, y, ev)


def credit_default():
    """Default of credit card clients, Taiwan 2005 (Yeh and Lien 2009), OpenML
    42477. Population shift by education: graduate school (x3 = 1) ->
    university (x3 = 2). Task: default next month."""
    df = _openml(42477)
    ed = df['x3'].to_numpy()
    ev = [{'event': 'graduate->university', 'shift': 'population', 'pre': ed == 1, 'post': ed == 2}]
    y = df['y'].astype(int)
    return _finish(df.drop(columns=['id', 'y', 'x3']), y, ev)


def beijing_air():
    """Beijing multi-site air quality, hourly, 12 stations, Mar 2013 - Feb 2017
    (UCI 501). Temporal shift: first year -> last year (all stations);
    spatial shift: urban station Dongsi -> suburban station Huairou (all years).
    Task: PM2.5 above 75 (PM2.5 itself is removed from the features)."""
    z = _uci_zip(501, 'beijing+multi+site+air+quality+data')
    inner = zipfile.ZipFile(io.BytesIO(z.read('PRSA2017_Data_20130301-20170228.zip')))
    df = pd.concat([pd.read_csv(inner.open(n)) for n in sorted(inner.namelist()) if n.endswith('.csv')],
                   ignore_index=True)
    df = df.sort_values(['station', 'year', 'month', 'day', 'hour'], kind='stable').reset_index(drop=True)
    ym = df['year'] * 100 + df['month']
    st = df['station'].to_numpy()
    ev = [{'event': 'Mar13-Feb14->Mar16-Feb17', 'shift': 'temporal', 'pre': (ym <= 201402).to_numpy(),
           'post': (ym >= 201603).to_numpy()},
          {'event': 'Dongsi->Huairou', 'shift': 'spatial', 'pre': st == 'Dongsi', 'post': st == 'Huairou'}]
    y = (df['PM2.5'] > 75).astype(int)
    X = df.drop(columns=['No', 'year', 'day', 'station', 'PM2.5'])
    return _finish(_codes(X, _nonnumeric(X)), y, ev)


def gas_turbine():
    """Gas turbine CO and NOx emissions, hourly sensor averages 2011-2015
    (UCI 551). Temporal shift: 2011-2012 -> 2014-2015 (single years leave too
    few rows for the notebook-31B role split). Task: NOx above its median
    (NOx is removed from the features)."""
    z = _uci_zip(551, 'gas+turbine+co+and+nox+emission+data+set')
    df = pd.concat([pd.read_csv(z.open(f'gt_{yr}.csv')).assign(year=yr) for yr in range(2011, 2016)],
                   ignore_index=True)
    yr = df['year'].to_numpy()
    ev = [{'event': '2011-12->2014-15', 'shift': 'temporal', 'pre': yr <= 2012, 'post': yr >= 2014}]
    y = (df['NOX'] > df['NOX'].median()).astype(int)
    return _finish(df.drop(columns=['year', 'NOX']), y, ev)


LOADERS = {f.__name__: f for f in [acs_pubcov, covertype, diabetes130, online_news, census_kdd, fars,
                                   bank_marketing, kick, road_safety, rialto, dota2, appliances,
                                   nyc_taxi, house_sales, credit_default, beijing_air, gas_turbine]}

# Rows of these sources are consecutive readings in time order: roles are
# assigned by blocks of this many consecutive rows, so that neighbouring
# readings do not fall into different roles.
TIME_BLOCKS = {'bank_marketing': 50, 'rialto': 50, 'appliances': 48, 'beijing_air': 48, 'gas_turbine': 48}
