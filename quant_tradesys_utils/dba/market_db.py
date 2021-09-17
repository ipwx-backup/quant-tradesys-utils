import math
import os
import re
from datetime import date, datetime
from enum import Enum
from typing import *

import pandas as pd
import yaml

from ..utils import *
from .kvdb import *

__all__ = [
    'TickDB',
    'BarFreq', 'BarDB',
    'MarketDB',
]


# ======
# TickDB
# ======
class TickDB(FileKeyValueDB):

    def _process_tick(self, r):
        r['dateTime'] = datetime.fromtimestamp(r['dateTime'] * 0.001)
        for col in r:
            if r[col] is None:
                r[col] = math.nan
        return ObjectDict(r)

    def getDays(self) -> List[date]:
        return [datetime.strptime(k, '%Y-%m-%d').date() for k in self.getKeys()]

    def loadTicks(self, day) -> Optional[List[ObjectDict]]:
        r = self.getValue(day)
        if r is not None:
            r = [self._process_tick(i) for i in self._decode(r, is_vec=True)]
        return r

    def loadTicksDataFrame(self, day) -> Optional[pd.DataFrame]:
        r = self.loadTicks(day)
        if r is not None:
            r = pd.DataFrame(r)
            r.set_index('dateTime', inplace=True)
        return r


# =====
# BarDB
# =====
class BarFreq(str, Enum):
    # second bars
    BAR_1s = '1s'
    BAR_5s = '5s'
    BAR_10s = '10s'
    BAR_15s = '15s'
    BAR_30s = '30s'

    # minute bars
    BAR_1min = '1min'
    BAR_5min = '5min'
    BAR_15min = '15min'
    BAR_30min = '30min'

    # hour bars
    BAR_1h = '1h'

    # day bars
    BAR_1d = '1d'


class BarDB(SqliteKeyValueDB):

    def _process_bar(self, r):
        r['dateTime'] = datetime.fromtimestamp(r['endTs'] * 0.001)
        for col in r:
            if r[col] is None:
                r[col] = math.nan
        return ObjectDict(r)

    def _process_day_bar(self, k, r):
        r = self._process_bar(r)
        # NOTE: `dateTime` is populated from `endTs`.
        #
        # While in day-time, night bars will only have `endTs` equals to the end timestamp of the night-time,
        # and will not be the same as the date of the day bar.
        # (i.e., `r['date'] = r.pop('dateTime').date()` cannot be used)
        #
        # Thus we need to directly use `day` as its date.
        if isinstance(k, str):
            k = datetime.strptime(k, '%Y-%m-%d')
        if isinstance(k, datetime):
            k = k.date()
        r['date'] = k
        r.pop('dateTime', None)
        return r

    def getDays(self) -> List[date]:
        return [datetime.strptime(k, '%Y-%m-%d').date() for k in self.getKeys()]

    def loadDayBar(self, day) -> Optional[ObjectDict]:
        r = self.getValue(day)
        if r is not None:
            r = self._decode(r, is_vec=False)
            if r is not None:
                r = self._process_day_bar(day, r)
        return r

    def loadDayBars(self, start, end) -> Optional[List[ObjectDict]]:
        return [
            self._process_day_bar(k, self._decode(v, is_vec=False))
            for k, v in self.getRangeValues(start, end, return_keys=True)
        ]

    def loadDayBarsDataFrame(self, start, end) -> Optional[pd.DataFrame]:
        r = self.loadDayBars(start, end)
        if r:
            r = pd.DataFrame(data=r)
            r.set_index('date', inplace=True)
            return r

    def loadBars(self,
                 start: KeyType,
                 end: Optional[KeyType] = None  # if not specified, `end` = `start`
                 ) -> Optional[List[ObjectDict]]:
        rows = None
        if end is None:
            r = self.getValue(start)
            if r is not None:
                rows = [self._process_bar(i) for i in self._decode(r, is_vec=True)]
        else:
            rs = self.getRangeValues(start, end)
            if rs:
                rows = []
                for r in rs:
                    rows.extend((self._process_bar(i) for i in self._decode(r, is_vec=True)))
        return rows

    def loadBarsDataFrame(self,
                          start: KeyType,
                          end: Optional[KeyType] = None  # if not specified, `end` = `start`
                          ) -> Optional[pd.DataFrame]:
        r = self.loadBars(start, end)
        if r is not None:
            r = pd.DataFrame(r)
            if len(r) > 0:
                r.set_index('dateTime', inplace=True)
        return r


# ===========
# DayFactorDB
# ===========
class DayFactorDB(SqliteKeyValueDB):

    def getDays(self) -> List[date]:
        return [datetime.strptime(k, '%Y-%m-%d').date() for k in self.getKeys()]

    def load(self, day) -> Optional[Any]:
        return self._decode(self.getValue(day), is_vec=False)

    def store(self, day, obj: Any):
        self.putValue(day, self._encode(obj))


# ========
# MarketDB
# ========
class MarketDB(object):

    def __init__(self, root_dir: Optional[str] = None):
        if root_dir is None:
            candidates = filter(
                lambda s: s,
                [
                    os.environ.get('QUANT_TRADESYS_CONFIG_FILE', None),
                    '/etc/quant-tradesys.yml',
                ]
            )
            for cand in candidates:
                with open(cand, 'r', encoding='utf-8') as f:
                    cfg = yaml.safe_load(f.read())
                    root_dir = os.path.abspath(
                        os.path.join(
                            cfg['market_db']['data_dir'],
                            cfg.get('data_ns', 'tradesys'),
                            'shared'
                        )
                    )
                break
        if root_dir is None:
            raise NotImplementedError('No quant-tradesys config file can be loaded, `root_dir` is required.')
        self.root_dir = root_dir

    # vtSymbol related operations
    _VTSYMBOL_PREFIX_PATTERN = re.compile(r'^([A-Za-z]{1,2}).*')
    _VTSYMBOL_PATTERN = re.compile(r'^([A-Za-z]{1,2})\d{4}\.(CFFEX|SHFE|CZCE|DCE)$')

    def _vt_prefix(self, vt_symbol: str):
        return self._VTSYMBOL_PREFIX_PATTERN.match(vt_symbol).group(1)

    def _list_symbols_impl(self, parent_dir) -> Generator[str, None, None]:
        for name in os.listdir(parent_dir):
            if self._VTSYMBOL_PATTERN.match(name):
                yield name

    def _list_symbols(self, parent_dir, s: Optional[str] = None) -> List[str]:
        def g():
            if s is None:
                for name in os.listdir(parent_dir):
                    p = os.path.join(parent_dir, name)
                    if os.path.isdir(p):
                        yield from self._list_symbols_impl(p)
            elif self._VTSYMBOL_PATTERN.match(s):
                p = os.path.join(parent_dir, self._vt_prefix(s), s)
                if os.path.exists(p):
                    yield s
            else:
                p = os.path.join(parent_dir, s)
                if os.path.isdir(p):
                    yield from self._list_symbols_impl(p)
        return sorted(g())

    # tick database
    def getTickVTSymbols(self, prefix: Optional[str] = None) -> List[str]:
        return list(self._list_symbols(os.path.join(self.root_dir, 'tick'), prefix))

    def openTickDBForRead(self, vtSymbol):
        p = os.path.join(self.root_dir, 'tick', self._vt_prefix(vtSymbol), vtSymbol)
        return TickDB(p)

    # bar database
    def getBarVTSymbols(self, prefix: Optional[str] = None) -> List[str]:
        return list(self._list_symbols(os.path.join(self.root_dir, 'bar'), prefix))

    def openBarDBForRead(self, vtSymbol: str, freq: Union[BarFreq, str]) -> BarDB:
        if isinstance(freq, str):
            freq = BarFreq(freq)
        p = os.path.join(self.root_dir, 'bar', self._vt_prefix(vtSymbol), vtSymbol, f'bar_{freq.value}.db')
        if not os.path.isfile(p):
            raise IOError(f'Bar database not exist: {p}')
        return BarDB(p)

    # day factors955
    def getDayFactorVTSymbols(self, factorName: str, prefix: Optional[str] = None) -> List[str]:
        return list(self._list_symbols(os.path.join(self.root_dir, 'dayFactor', factorName), prefix))

    def openDayFactorDBForRead(self, factorName: str, vtSymbol: str):
        p = os.path.join(self.root_dir, 'dayFactor', factorName, self._vt_prefix(vtSymbol), vtSymbol, f'factor.db')
        if not os.path.isfile(p):
            raise IOError(f'DayFactor database not exist: {p}')
        return DayFactorDB(p)

    def openDayFactorDBForWrite(self, factorName: str, vtSymbol: str):
        p = os.path.join(self.root_dir, 'dayFactor', factorName, self._vt_prefix(vtSymbol), vtSymbol, f'factor.db')
        return DayFactorDB(p)
