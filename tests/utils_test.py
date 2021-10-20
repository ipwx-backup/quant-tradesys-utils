import unittest
from datetime import datetime

import pandas as pd

from quant_tradesys_utils.utils import *


class UtilsTestCase(unittest.TestCase):

    def test_split_by_day(self):
        # no night
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 4},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 5},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 6},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 9},
                ]
            ).set_index('dateTime')
        )
        self.assertEqual(len(df_list), 3)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-02 08:30:00', '2020-01-02 13:00:00', '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-05 08:30:00', '2020-01-05 13:00:00', '2020-01-05 16:30:00']
        )

        # with night #1
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 1, 19, 30, 0), 'value': 4},
                    {'dateTime': datetime(2020, 1, 1, 23, 30, 0), 'value': 5},
                    {'dateTime': datetime(2020, 1, 2, 0, 30, 0), 'value': 6},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 9},
                    {'dateTime': datetime(2020, 1, 2, 19, 30, 0), 'value': 10},
                    {'dateTime': datetime(2020, 1, 2, 23, 30, 0), 'value': 11},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 13},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 14},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 15},
                ]
            ).set_index('dateTime')
        )
        self.assertEqual(len(df_list), 3)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-01 19:30:00',
             '2020-01-01 23:30:00',
             '2020-01-02 00:30:00',
             '2020-01-02 08:30:00',
             '2020-01-02 13:00:00',
             '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-02 19:30:00',
             '2020-01-02 23:30:00',
             '2020-01-05 08:30:00',
             '2020-01-05 13:00:00',
             '2020-01-05 16:30:00']
        )

        # with night #2
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 1, 19, 30, 0), 'value': 4},
                    {'dateTime': datetime(2020, 1, 1, 23, 30, 0), 'value': 5},
                    {'dateTime': datetime(2020, 1, 2, 0, 30, 0), 'value': 6},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 9},
                    {'dateTime': datetime(2020, 1, 2, 19, 30, 0), 'value': 10},
                    {'dateTime': datetime(2020, 1, 2, 23, 30, 0), 'value': 11},
                    {'dateTime': datetime(2020, 1, 3, 0, 30, 0), 'value': 12},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 13},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 14},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 15},
                ]
            ).set_index('dateTime')
        )
        self.assertEqual(len(df_list), 3)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-01 19:30:00',
             '2020-01-01 23:30:00',
             '2020-01-02 00:30:00',
             '2020-01-02 08:30:00',
             '2020-01-02 13:00:00',
             '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-02 19:30:00',
             '2020-01-02 23:30:00',
             '2020-01-03 00:30:00',
             '2020-01-05 08:30:00',
             '2020-01-05 13:00:00',
             '2020-01-05 16:30:00']
        )

        # with night #3
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 9},
                    {'dateTime': datetime(2020, 1, 2, 19, 30, 0), 'value': 10},
                    {'dateTime': datetime(2020, 1, 2, 23, 30, 0), 'value': 11},
                    {'dateTime': datetime(2020, 1, 3, 0, 30, 0), 'value': 12},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 13},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 14},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 15},
                ]
            ).set_index('dateTime')
        )
        self.assertEqual(len(df_list), 3)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-02 08:30:00',
             '2020-01-02 13:00:00',
             '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-02 19:30:00',
             '2020-01-02 23:30:00',
             '2020-01-03 00:30:00',
             '2020-01-05 08:30:00',
             '2020-01-05 13:00:00',
             '2020-01-05 16:30:00']
        )

    def test_split_by_day_with_night_split(self):
        # no night
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 4},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 5},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 6},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 9},
                ]
            ).set_index('dateTime'),
            split_after_night=True,
        )
        self.assertEqual(len(df_list), 3)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-02 08:30:00', '2020-01-02 13:00:00', '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-05 08:30:00', '2020-01-05 13:00:00', '2020-01-05 16:30:00']
        )

        # with night #1
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 1, 19, 30, 0), 'value': 4},
                    {'dateTime': datetime(2020, 1, 1, 23, 30, 0), 'value': 5},
                    {'dateTime': datetime(2020, 1, 2, 0, 30, 0), 'value': 6},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 9},
                    {'dateTime': datetime(2020, 1, 2, 19, 30, 0), 'value': 10},
                    {'dateTime': datetime(2020, 1, 2, 23, 30, 0), 'value': 11},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 13},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 14},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 15},
                ]
            ).set_index('dateTime'),
            split_after_night=True,
        )
        self.assertEqual(len(df_list), 5)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-01 19:30:00',
             '2020-01-01 23:30:00',
             '2020-01-02 00:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-02 08:30:00',
             '2020-01-02 13:00:00',
             '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[3].index.map(str).tolist(),
            ['2020-01-02 19:30:00',
             '2020-01-02 23:30:00']
        )
        self.assertEqual(
            df_list[4].index.map(str).tolist(),
            ['2020-01-05 08:30:00',
             '2020-01-05 13:00:00',
             '2020-01-05 16:30:00']
        )

        # with night #2
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 1, 19, 30, 0), 'value': 4},
                    {'dateTime': datetime(2020, 1, 1, 23, 30, 0), 'value': 5},
                    {'dateTime': datetime(2020, 1, 2, 0, 30, 0), 'value': 6},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 9},
                    {'dateTime': datetime(2020, 1, 2, 19, 30, 0), 'value': 10},
                    {'dateTime': datetime(2020, 1, 2, 23, 30, 0), 'value': 11},
                    {'dateTime': datetime(2020, 1, 3, 0, 30, 0), 'value': 12},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 13},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 14},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 15},
                ]
            ).set_index('dateTime'),
            split_after_night=True,
        )
        self.assertEqual(len(df_list), 5)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-01 19:30:00',
             '2020-01-01 23:30:00',
             '2020-01-02 00:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-02 08:30:00',
             '2020-01-02 13:00:00',
             '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[3].index.map(str).tolist(),
            ['2020-01-02 19:30:00',
             '2020-01-02 23:30:00',
             '2020-01-03 00:30:00']
        )
        self.assertEqual(
            df_list[4].index.map(str).tolist(),
            ['2020-01-05 08:30:00',
             '2020-01-05 13:00:00',
             '2020-01-05 16:30:00']
        )

        # with night #3
        df_list = split_by_day(
            pd.DataFrame(
                [
                    {'dateTime': datetime(2020, 1, 1, 8, 30, 0), 'value': 1},
                    {'dateTime': datetime(2020, 1, 1, 13, 0, 0), 'value': 2},
                    {'dateTime': datetime(2020, 1, 1, 16, 30, 0), 'value': 3},
                    {'dateTime': datetime(2020, 1, 2, 8, 30, 0), 'value': 7},
                    {'dateTime': datetime(2020, 1, 2, 13, 0, 0), 'value': 8},
                    {'dateTime': datetime(2020, 1, 2, 16, 30, 0), 'value': 9},
                    {'dateTime': datetime(2020, 1, 2, 19, 30, 0), 'value': 10},
                    {'dateTime': datetime(2020, 1, 2, 23, 30, 0), 'value': 11},
                    {'dateTime': datetime(2020, 1, 3, 0, 30, 0), 'value': 12},
                    {'dateTime': datetime(2020, 1, 5, 8, 30, 0), 'value': 13},
                    {'dateTime': datetime(2020, 1, 5, 13, 0, 0), 'value': 14},
                    {'dateTime': datetime(2020, 1, 5, 16, 30, 0), 'value': 15},
                ]
            ).set_index('dateTime'),
            split_after_night=True,
        )
        self.assertEqual(len(df_list), 4)
        self.assertEqual(
            df_list[0].index.map(str).tolist(),
            ['2020-01-01 08:30:00', '2020-01-01 13:00:00', '2020-01-01 16:30:00']
        )
        self.assertEqual(
            df_list[1].index.map(str).tolist(),
            ['2020-01-02 08:30:00',
             '2020-01-02 13:00:00',
             '2020-01-02 16:30:00']
        )
        self.assertEqual(
            df_list[2].index.map(str).tolist(),
            ['2020-01-02 19:30:00',
             '2020-01-02 23:30:00',
             '2020-01-03 00:30:00']
        )
        self.assertEqual(
            df_list[3].index.map(str).tolist(),
            ['2020-01-05 08:30:00',
             '2020-01-05 13:00:00',
             '2020-01-05 16:30:00']
        )
