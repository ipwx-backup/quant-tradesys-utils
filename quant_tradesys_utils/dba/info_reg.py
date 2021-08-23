import bisect
import json
import os
from datetime import date, datetime
from typing import *

__all__ = ['InfoRegistry', 'info_registry']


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


info_registry = InfoRegistry()
