import bisect
import ujson as json
import os
from datetime import date, datetime
import time
from typing import *

from ..utils import getVTSymbolPrefix


__all__ = ['InfoRegistry', 'get_info_registry']


class InfoRegistry(object):

    def __init__(self):
        self.root_dir = os.path.join(os.path.split(os.path.abspath(__file__))[0], '../data/info_reg')
        self._trading_days = {}
        self._aliases = {}

    def _parse_date(self, day: Union[datetime, date, str]):
        if day == 'today' or day == 'now':
            return datetime.now().date()
        if isinstance(day, str):
            day = datetime.strptime(day, '%Y-%m-%d').date()
        if isinstance(day, datetime):
            day = day.date()
        return day

    def getTradingTotalSeconds(self, vtSymbol: str):
        def get_total_secs(tradingTimes):
            _str_to_time = lambda x: time.mktime(time.strptime(x, "%H:%M:%S"))
            total_seconds = 0.0
            for timespan in tradingTimes:
                dt = _str_to_time(timespan['end']) - _str_to_time(timespan['start'])
                total_seconds += dt
            return total_seconds

        symbol = getVTSymbolPrefix(vtSymbol)
        fpath = os.path.join(self.root_dir, f'VTSymbolTime/{symbol}.json')
        if os.path.isfile(fpath):
            with open(fpath, 'r', encoding='utf-8') as f:
                items = json.loads(f.read())['items']
                for item in items:
                    if item['vtSymbol'] == vtSymbol:
                        total_trading_secs = get_total_secs(item['tradingTimes'])
                        return total_trading_secs
        raise Exception(f"vtSymbol {vtSymbol} not found in database.")

    def getEstimatedNumBarsPerDay(self, vtSymbol: str, freq: str):
        total_secs = self.getTradingTotalSeconds(vtSymbol)
        if freq[-1] == 's':
            multiples = 1
            num = int(freq[:-1])
        elif freq[-3:] == 'min':
            multiples = 60
            num = int(freq[:-3])
        elif freq[-1] == 'h':
            multiples = 3600
            num = int(freq[:-1])
        elif freq[-1] == 'd':
            multiples = total_secs
            num = int(freq[:-1])
        else:
            raise Exception(f'unsupported frequency {freq}.')
        return int(total_secs/(num*multiples))

    def getTradingDays(self,
                       exchange: str = 'CFFEX',
                       since: Optional[Union[datetime, date, str]] = None,
                       until: Optional[Union[datetime, date, str]] = 'today'):
        days = self._trading_days.get(exchange)
        if since is not None:
            since = self._parse_date(since)
        if until is not None:
            until = self._parse_date(until)

        if days is None:
            day_file = os.path.join(self.root_dir, f'TradingDay/{exchange}.json')
            if os.path.isfile(day_file):
                with open(day_file, 'r', encoding='utf-8') as f:
                    o = json.loads(f.read())['days']
                    days = self._trading_days[exchange] = sorted([datetime.strptime(i, '%Y-%m-%d').date() for i in o])

        if days is not None:
            days = [d for d in days if (since is None or d >= since) and (until is None or d <= until)]
        return days

    def getRealVTSymbol(self,
                        vtSymbol: str,
                        day: Union[datetime, date, str],
                        **kwargs) -> str:
        default = kwargs.get('default', vtSymbol)
        day = self._parse_date(day)

        # load the alias file
        alias = self._aliases.get(vtSymbol)
        if alias is None:
            alias_file = os.path.join(self.root_dir, f'VTSymbolAlias/{vtSymbol}.json')
            if os.path.isfile(alias_file):
                with open(alias_file, 'r', encoding='utf-8') as f:
                    o = json.loads(f.read())['mapping']
                    o = sorted(o, key=lambda i: i['startDate'])
                    alias = self._aliases[vtSymbol] = (
                        [datetime.strptime(i['startDate'], '%Y-%m-%d').date() for i in o],
                        [i['vtSymbol'] for i in o]
                    )

        if alias is None:
            return default

        # find the vtSymbol
        dates, symbols = alias
        idx = bisect.bisect_left(dates, day)

        if idx >= len(dates) or dates[idx] > day:
            idx -= 1
        if idx >= 0:
            return symbols[idx]
        return default
    
    def getAllVTSymbols(self):
        path = os.path.join(self.root_dir, 'VTSymbolAlias')
        files = []
        for p in os.listdir(path):
            if len(p) <= 5 or p[-5:] != '.json' or '主力' not in p:
                continue
            if '前' in p or '次' in p:
                continue
            p = os.path.join(path, p)
            if os.path.isfile(p):
                files.append(p)
        vtsymbols = []
        for p in files:
            with open(p, 'r') as f:
                symbol_mapping = json.loads(f.read())
                vtsymbols.append(symbol_mapping['name'])
                for item in symbol_mapping['mapping']:
                    vtsymbols.append(item['vtSymbol'])
        return vtsymbols
    
    def getContractTimeSpan(self, contract: str):
        assert "主力" in contract
        start = None
        end = None
        path = os.path.join(self.root_dir, 'VTSymbolAlias')
        with open(os.path.join(path,contract+'.json')) as f:
            symbol_mapping = json.loads(f.read())
            start = symbol_mapping['mapping'][0]['startDate']
        path = os.path.join(self.root_dir, 'VTSymbolTime')
        with open(os.path.join(path,contract[:-2]+'.json')) as f:
            info = json.loads(f.read())
            t1 = str(self._parse_date('today'))
            t2 = info['items'][-1]['lastTradeDate']
            end = t1 if t1 < t2 else t2
        return [start, end]

_info_registry = None


def get_info_registry():
    global _info_registry
    if _info_registry is None:
        _info_registry = InfoRegistry()
    return _info_registry
