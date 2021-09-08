import bisect

import lazy_object_proxy
import ujson as json
import os
from datetime import date, datetime
import time
from typing import *

from ..utils import getVTSymbolPrefix


__all__ = [
    'InfoRegistry', 'get_info_registry',
    'info_registry'  # legacy reference
]


class InfoRegistry(object):

    def __init__(self):
        candidate_dir = [
            '/opt/quant-tradesys/info-registry',
            os.path.expanduser('~/.quant-tradesys-info-registry/info-registry'),
        ]

        self.root_dir = None
        for path in candidate_dir:
            version_file = os.path.join(path, 'version.json')
            if os.path.isfile(version_file):
                with open(version_file, 'r', encoding='utf-8') as f:
                    cnt = f.read().strip()
                    if cnt:
                        obj = json.loads(cnt)
                        ts = obj['updateTime'] / 1000.
                        if time.time() - ts <= 86400 * 7:
                            self.root_dir = path
                            break

        if self.root_dir is None:
            raise IOError(
                f'Info-registry data is not installed or is too old.'
                f'Please (re-)install it by:\n'
                f'  curl http://192.168.0.7:12080/ipwx/quant-tradesys-info-registry/-/raw/master/net-install.sh | sh'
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

    def getTradingTotalSeconds(self, vtSymbol: str):
        def get_total_secs(tradingTimes):
            _str_to_time = lambda x: time.mktime(time.strptime(x, "%H:%M:%S"))
            total_seconds = 0.0
            for timespan in tradingTimes:
                dt = _str_to_time(timespan['end']) - _str_to_time(timespan['start'])
                total_seconds += dt
            return total_seconds

        prefix = getVTSymbolPrefix(vtSymbol)
        fpath = os.path.join(self.root_dir, f'VTSymbolTime/{prefix}.json')
        if os.path.isfile(fpath):
            with open(fpath, 'r', encoding='utf-8') as f:
                items = json.loads(f.read())['items']
                item = items[-1]
                for i in items:
                    if i['vtSymbol'] == vtSymbol:
                        item = i
                        break
                total_trading_secs = get_total_secs(item['tradingTimes'])
                return total_trading_secs
        else:
            raise Exception(f"File not found: {fpath}")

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


_info_registry = None


def get_info_registry():
    global _info_registry
    if _info_registry is None:
        _info_registry = InfoRegistry()
    return _info_registry


info_registry = lazy_object_proxy.Proxy(get_info_registry)
