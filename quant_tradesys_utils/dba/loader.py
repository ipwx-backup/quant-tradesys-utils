import os
import time
from datetime import datetime, date
from typing import *

import filelock
import pandas as pd

from ..constants import *
from .info_reg import get_info_registry
from .market_db import *

__all__ = ['resolveVTSymbols', 'loadTicks', 'loadBars', 'cachedLoadBars']


def resolveVTSymbols(vtSymbol: str,
                     since: Optional[Union[str, date, datetime]] = None,
                     until: Optional[Union[str, date, datetime]] = 'today') -> List[Tuple[date, str]]:
    ret = []
    info_registry = get_info_registry()
    for day in info_registry.getTradingDays(since=since, until=until):
        S = info_registry.getRealVTSymbol(vtSymbol, day)
        ret.append((day, S))
    return ret


def loadTicks(vtSymbol: str,
              since: Union[str, date, datetime],
              until: Union[str, date, datetime],
              market_db: Optional[MarketDB] = None) -> Optional[pd.DataFrame]:
    lastVTSymbol = None
    db = None
    ret = []

    if market_db is None:
        market_db = MarketDB()

    try:
        for day, S in resolveVTSymbols(vtSymbol, since=since, until=until):
            if S != lastVTSymbol:
                try:
                    if db is not None:
                        db.close()
                    db = market_db.openTickDBForRead(S)
                    db.open()
                except Exception:
                    db = None
                lastVTSymbol = S

            if db is not None:
                df = db.loadTicksDataFrame(day)
                if df is not None:
                    if 'provider' in df:
                        df.drop(columns=['provider'], inplace=True)
                    if 'vtSymbol' not in df:
                        df['vtSymbol'] = S
                    ret.append(df)

    finally:
        if db is not None:
            db.close()
            db = None

    if ret:
        return pd.concat(ret, axis=0)


def loadBars(vtSymbol: str,
             freq: Union[BarFreq, str],
             since: Optional[Union[str, date, datetime]] = EPOCH_DATE,
             until: Optional[Union[str, date, datetime]] = 'today',
             market_db: Optional[MarketDB] = None) -> Optional[pd.DataFrame]:
    if isinstance(freq, str):
        freq = BarFreq(freq)
    if market_db is None:
        market_db = MarketDB()

    # batch load by the vtSymbols
    def commit_to_load():
        if to_load:
            try:
                db = market_db.openBarDBForRead(to_load[0][1], freq)
                db.open()
            except Exception:  # db open error, probably no db
                return

            try:
                if freq == BarFreq.BAR_1d:
                    fn = db.loadDayBarsDataFrame
                else:
                    fn = db.loadBarsDataFrame
                df = fn(to_load[0][0], to_load[-1][0])

                if df is not None and len(df) > 0:
                    loaded.append(df)
            finally:
                db.close()


    to_load = []
    loaded = []
    for day, S in resolveVTSymbols(vtSymbol, since=since, until=until):
        if to_load and S != to_load[-1][1]:
            commit_to_load()
            to_load.clear()
        to_load.append((day, S))

    if to_load:
        commit_to_load()

    # return the result
    if loaded:
        return pd.concat(loaded, axis=0)


def cachedLoadBars(vtSymbol: str, freq: Union[BarFreq, str], cache_dir: Optional[str] = None):
    if cache_dir is None:
        cache_dir = os.path.expanduser('~/.cache/quant-tradesys-utils/dba/bar')
    else:
        cache_dir = os.path.abspath(cache_dir)
    cache_file = os.path.join(cache_dir, f'{vtSymbol}_{freq.value if isinstance(freq, BarFreq) else freq}.hdf')
    lock_file = cache_file + '.lock'

    if not os.path.isdir(cache_dir):
        os.makedirs(cache_dir, exist_ok=True)

    with filelock.FileLock(lock_file):
        # after acquiring the lock, re-check the cached file again
        if os.path.isfile(cache_file):
            if os.stat(cache_file).st_mtime + HDF_CACHE_TTL > time.time():
                return pd.read_hdf(cache_file, key='data')
            os.remove(cache_file)

        # load data
        df = loadBars(vtSymbol, freq)
        df.to_hdf(cache_file, key='data')

        # save cache file
        now_ts = time.time()
        os.utime(cache_file, (now_ts, now_ts))

    return df
