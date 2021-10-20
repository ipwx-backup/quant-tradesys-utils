import re
from typing import *

import numpy as np
import pandas as pd

__all__ = [
    'ObjectDict',
    'getVTSymbolPrefix',
    'split_by_day',
]


class ObjectDict(dict):
    def __getattr__(self, name):
        if name in self:
            return self[name]
        else:
            return object.__getattribute__(self, name)


def getVTSymbolPrefix(vtSymbol):
    """
    Get the prefix of vtSymbol.

    >>> getVTSymbolPrefix('IF2109.CFFEX')
    'IF'
    >>> getVTSymbolPrefix('IF主力')
    'IF'
    >>> getVTSymbolPrefix('T2109.CFFEX')
    'T'
    >>> getVTSymbolPrefix('T主力')
    'T'
    """

    m = re.match('^([A-Za-z]{1,2}).*', vtSymbol)
    if m:
        return m.group(1)
    return vtSymbol


def split_by_day(df: pd.DataFrame, split_after_night: bool = False) -> List[pd.DataFrame]:
    from datetime import time

    dates = np.array(df.index.map(lambda o: o.date()))
    times = np.array(df.index.map(lambda o: o.time()))

    # generate the mask for selecting break positions
    mask = (
        # this condition is activated for day-only contracts
        ((dates[:-1] != dates[1:]) & (times[:-1] < time(17, 0)) & (times[:-1] > time(7, 0))) |
        # this condition is activated for day-night contracts
        ((times[:-1] < time(17, 0)) & (times[1:] > time(19, 0)))  # day->night positions
    )

    if split_after_night:
        mask |= (
            # this condition is activated for day-night contracts, where night period ends before 24:00
            ((dates[:-1] != dates[1:]) & (times[:-1] > time(19, 0)) & (times[1:] > time(7, 0))) |
            # this condition is activated for day-night contracts, where night period ends after 24:00
            (times[:-1] < time(3, 0)) & (times[1:] > time(7, 0))
        )

    break_pos = np.where(mask)[0]

    ret = []
    start_idx = 0
    for end_idx in break_pos:
        end_idx += 1
        if end_idx > start_idx:
            ret.append(df.iloc[start_idx: end_idx])
        start_idx = end_idx

    if start_idx < len(df):
        ret.append(df.iloc[start_idx:])

    return ret
