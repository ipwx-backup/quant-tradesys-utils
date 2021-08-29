import json
import os
from datetime import datetime, date
from typing import *

import numpy as np
import pandas as pd

try:
    from quant_tradesys_host.types import DateTime
except ImportError:
    DateTime = None

__all__ = ['BackTestFactors', 'load_backtest_factors']


class BackTestFactors(object):
    """Class to help get pre-computed backtest factors."""

    def __init__(self, df: pd.DataFrame):
        # the dataframe
        self._df = df

        # the current factor
        self._row = {}
        self._row_index = -1
        self._row_count = len(df)

        # parse the times
        v = df.index[0]
        if isinstance(v, datetime):
            self._timestamps = np.array([
                datetime(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second, dt.microsecond).timestamp() * 1000
                for dt in df.index
            ])
        elif isinstance(v, date):
            self._timestamps = np.array([
                datetime(d.year, d.month, d.day, 4, 30).timestamp() * 1000
                for d in df.index
            ])
        elif isinstance(v, (int, float, np.int64)):
            self._timestamps = df.index
        else:
            raise TypeError(f'`df.index` is neither date nor datetime type: got {type(df.index[0])}')

    def __repr__(self):
        if self._row_index < 0 or self._row_index >= self._row_count:
            return f'BackTestFactors(None)'
        return f'BackTestFactors([{datetime.fromtimestamp(self._timestamps[self._row_index] / 1000.)}]: {self._row})'

    def __getattr__(self, item):
        return self._row[item]

    @property
    def original_df(self) -> pd.DataFrame:
        return self._df

    def move_forward(self, now):
        # get the current timestamp
        if DateTime is not None and isinstance(now, DateTime):
            now = now.timestamp
        elif isinstance(now, datetime):
            now = now.timestamp() * 1000
        now = int(now + 500) // 1000 * 1000  # round to second

        # move forward row
        old_index = self._row_index
        next_index = self._row_index + 1
        while next_index < self._row_count and self._timestamps[next_index] <= now:
            self._row_index = next_index
            next_index += 1
        if self._row_index != old_index:
            self._row.update(self._df.iloc[self._row_index])


def load_backtest_factors(path: str, index_col: Optional[str] = None) -> BackTestFactors:
    # date(time) parsers
    def _parse_datetime(s):
        if isinstance(s, str):
            return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')
        return s

    def _parse_date(s):
        if isinstance(s, str):
            return datetime.strptime(s, '%Y-%m-%d').date()
        return s

    # resolve backtest data file
    if path.startswith('@') and not path.startswith('@/'):
        data_mappings_file = os.environ.get('QUANT_TRADESYS_BACKTEST_DATA_MAPPING_FILE')
        if data_mappings_file is not None and os.path.isfile(data_mappings_file):
            with open(data_mappings_file, 'r', encoding='utf-8') as f:
                data_mappings = json.loads(f.read())
            if path in data_mappings:
                path = data_mappings[path]
        else:
            raise RuntimeError(
                f'env["QUANT_TRADESYS_BACKTEST_DATA_MAPPING_FILE"] (equal to {data_mappings_file!r}) '
                f'is not specified or does not exist, '
                f'thus the special path cannot be resolved: {path!r}.'
            )

    if path.startswith('@/'):
        data_dir = os.environ.get('QUANT_TRADESYS_BACKTEST_DATA_DIR')
        if data_dir is None:
            raise RuntimeError(
                f'env["QUANT_TRADESYS_BACKTEST_DATA_DIR"] is not specified, '
                f'thus the special path cannot be resolved: {path!r}.'
            )
        path = os.path.join(data_dir, path[2:])

    # read the data file
    ext = os.path.splitext(path)[-1]
    if ext == '.hdf':
        df = pd.read_hdf(path)
        if index_col is not None:
            df.set_index(index_col, inplace=True)
    elif ext == '.csv':
        df = pd.read_csv(path)
        if index_col is not None:
            df.set_index(index_col, inplace=True)
        else:
            for col, type_cast in [('dateTime', _parse_datetime), ('date', _parse_date), ('endTs', None)]:
                if col in df:
                    if type_cast is not None:
                        df[col] = df[col].map(type_cast)
                    df.set_index(col, inplace=True)
                    break
            else:
                raise RuntimeError(f'Cannot infer the index column, `index_col` must be specified.  '
                                   f'Existing columns: {list(df)}')
    else:
        raise IOError(f'Unsupported file extension: {ext}')

    return BackTestFactors(df)
