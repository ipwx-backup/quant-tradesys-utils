import bisect

import os
# import orjson as json
import re
import time
import ujson as json
from datetime import date, datetime
from typing import *

from ..utils import getVTSymbolPrefix


__all__ = [
    'InfoRegistry', 'get_info_registry',
]


class InfoRegistry(object):

    def __init__(self):
        candidate_dir = [
            os.path.realpath(os.path.join(os.path.split(os.path.abspath(__file__))[0], '../data')),
            os.path.expanduser('~/.quant-tradesys-info-registry/info-registry'),
            '/opt/quant-tradesys/info-registry',
        ]

        self.root_dir = None
        version_ts = None

        for i, path in enumerate(candidate_dir):
            version_file = os.path.join(path, 'version.json')
            if os.path.isfile(version_file):
                with open(version_file, 'r', encoding='utf-8') as f:
                    cnt = f.read().strip()
                    if cnt:
                        obj = json.loads(cnt)
                        ts = obj['updateTime'] / 1000.
                        if (version_ts is None or ts > version_ts) and (i == 0 or time.time() - ts <= 86400 * 7):
                            self.root_dir = path
                            version_ts = ts

        if self.root_dir is None:
            raise IOError(
                f'Info-registry data is not installed or is too old.\n'
                f'Please (re-)install it by:\n'
                f'  curl http://192.168.2.150:12080/ipwx/quant-tradesys-info-registry/-/raw/master/net-install.sh | sh'
            )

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

    def getContract(self, vtSymbol: str):
        vtSymbol = str(vtSymbol)

        # pre-processing: if we're query about some known VTSymbol alias, we only want
        # to pick up a contract which belongs to this VTSymbol alias
        alias = self._loadVTSymbolAliasFile(vtSymbol)
        if alias is None:
            alias_names = None
        else:
            alias_names = set(alias[1])

        # now determine which contract information to use
        prefix = getVTSymbolPrefix(vtSymbol)
        path = os.path.join(self.root_dir, f'Contract/{prefix}.json')
        with open(path, 'r', encoding='utf-8') as f:
            items = json.loads(f.read())['contracts']
            first_item = None
            now = datetime.now().date()
            for i in items:
                if i['vtSymbol'] == vtSymbol:
                    return i
                if alias_names and (i['vtSymbol'] not in alias_names):
                    # filter out unwanted contracts
                    continue
                dt = datetime.strptime(i['expireDate'], '%Y-%m-%d').date()
                if dt > now and first_item is None:
                    first_item = i
            if first_item is not None:
                return first_item
            return items[-1]

    def getVTSymbolTime(self, vtSymbol: str):
        vtSymbol = str(vtSymbol)
        prefix = getVTSymbolPrefix(vtSymbol)
        path = os.path.join(self.root_dir, f'VTSymbolTime/{prefix}.json')
        with open(path, 'r', encoding='utf-8') as f:
            items = json.loads(f.read())['items']
            first_item = None
            now = datetime.now().date()
            for i in items:
                if i['vtSymbol'] == vtSymbol:
                    return i
                dt = datetime.strptime(i['lastTradeDate'], '%Y-%m-%d').date()
                if dt > now and first_item is None:
                    first_item = i
            if first_item is not None:
                return first_item
            return items[-1]

    def getTradingTotalSeconds(self, vtSymbol: str):
        vtSymbol = str(vtSymbol)
        def get_total_secs(tradingTimes):
            _str_to_time = lambda x: time.mktime(time.strptime(x, "%H:%M:%S"))
            total_seconds = 0.0
            for timespan in tradingTimes:
                dt = _str_to_time(timespan['end']) - _str_to_time(timespan['start'])
                total_seconds += dt
            return total_seconds
        c = self.getVTSymbolTime(vtSymbol)
        return get_total_secs(c['tradingTimes'])

    def getEstimatedNumBarsPerDay(self, vtSymbol: str, freq: str):
        vtSymbol = str(vtSymbol)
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

    def _loadVTSymbolAliasFile(self, vtSymbol: str):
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
        return alias

    def getRealVTSymbol(self,
                        vtSymbol: str,
                        day: Union[datetime, date, str],
                        **kwargs) -> str:
        vtSymbol = str(vtSymbol)
        default = kwargs.get('default', vtSymbol)
        day = self._parse_date(day)

        # load the alias file
        alias = self._loadVTSymbolAliasFile(vtSymbol)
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

    def getAllVTSymbols(self, no_alias: bool = False):
        root_dir = os.path.join(self.root_dir, 'VTSymbolAlias')
        pattern = re.compile(r'^([A-Za-z]+)主力\.json$')
        ret = []
        for name in os.listdir(root_dir):
            if not pattern.match(name):
                continue
            path = os.path.join(root_dir, name)
            with open(path, 'r', encoding='utf-8') as f:
                symbol_mapping = json.loads(f.read())
                if not no_alias:
                    ret.append(symbol_mapping['name'])
                for item in symbol_mapping['mapping']:
                    ret.append(item['vtSymbol'])
        return ret

    def getContractTimeSpan(self, contract: str):
        prefix = getVTSymbolPrefix(contract)
        start = None
        end = None

        # read the start time
        root_dir = os.path.join(self.root_dir, 'VTSymbolAlias')
        with open(os.path.join(root_dir, f'{prefix}主力.json')) as f:
            symbol_mapping = json.loads(f.read())
            start = symbol_mapping['mapping'][0]['startDate']

        # read the end time
        root_dir = os.path.join(self.root_dir, 'VTSymbolTime')
        with open(os.path.join(root_dir, f'{prefix}.json')) as f:
            info = json.loads(f.read())
            t1 = str(self._parse_date('today'))
            t2 = info['items'][-1]['lastTradeDate']
            end = t1 if t1 < t2 else t2
        return start, end


_info_registry = None


def get_info_registry():
    global _info_registry
    if _info_registry is None:
        _info_registry = InfoRegistry()
    return _info_registry
