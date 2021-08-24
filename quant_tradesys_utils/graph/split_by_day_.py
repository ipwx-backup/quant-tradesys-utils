from typing import *

import numpy as np
import pandas as pd

__all__ = ['split_by_day']


def split_by_day(df: pd.DataFrame) -> List[pd.DataFrame]:
    dates = np.array(df.index.map(lambda o: o.date()))
    break_pos = np.where(dates[:-1] != dates[1:])[0]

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
