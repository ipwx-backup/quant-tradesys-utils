from datetime import datetime, date
from typing import *

import pandas as pd

from .info_reg import info_registry
from .market_db import *

__all__ = ['resolveVTSymbols', 'loadTicks', 'loadBars']


def resolveVTSymbols(vtSymbol: str,
                     since: Optional[Union[str, date, datetime]] = None,
                     until: Optional[Union[str, date, datetime]] = 'today') -> List[Tuple[date, str]]:
    ret = []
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
             since: Optional[Union[str, date, datetime]] = '2016-01-01',
             until: Optional[Union[str, date, datetime]] = 'today',
             market_db: Optional[MarketDB] = None) -> Optional[pd.DataFrame]:
    lastVTSymbol = None
    db = None
    loadFn = None
    ret = []

    if isinstance(freq, str):
        freq = BarFreq(freq)

    if market_db is None:
        market_db = MarketDB()

    try:
        for day, S in resolveVTSymbols(vtSymbol, since=since, until=until):
            if S != lastVTSymbol:
                try:
                    if db is not None:
                        db.close()
                    db = market_db.openBarDBForRead(S, freq)
                    if freq == BarFreq.BAR_1d:
                        loadFn = db.loadDayBar
                    else:
                        loadFn = db.loadBarsDataFrame
                    db.open()
                except Exception:
                    db = None
                lastVTSymbol = S

            if db is not None:
                df = loadFn(day)
                if df is not None:
                    if 'vtSymbol' not in df:
                        df['vtSymbol'] = S
                    ret.append(df)

    finally:
        if db is not None:
            db.close()
            db = None

    if ret:
        if freq == BarFreq.BAR_1d:
            return pd.DataFrame(ret)
        else:
            return pd.concat(ret, axis=0)
