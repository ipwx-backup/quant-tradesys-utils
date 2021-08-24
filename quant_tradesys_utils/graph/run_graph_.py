from typing import *

import numpy as np
import pandas as pd

from .split_by_day_ import split_by_day

try:
    from quant_xpress import Graph, GraphDef, Named
except ImportError:
    Graph = GraphDef = None

__all__ = ['run_graph']


def run_graph(g,
              df: pd.DataFrame,
              reset_every_day: bool = False
              ) -> Optional[pd.DataFrame]:
    """Run graph `g` on the given `df`."""
    # gather the input names and output_names
    g_ = g
    g_reset_ = lambda: None

    if Graph is not None and isinstance(g, Graph):
        input_names = set(g.inputs)
    elif GraphDef is not None and isinstance(g, type) and issubclass(g, GraphDef):
        input_names = set(g.graph.inputs)
        g_ = g.graph
    elif hasattr(g, 'node_names') and hasattr(g, 'run'):
        input_names = set(n[6:] for n in g.node_names() if n.startswith('input_'))
        g_reset_ = g.reset_state
    else:
        raise ValueError(f'`g` seems not a Graph: {g!r}')

    # the function to compute on `df_in`
    def f(df_in):
        feed_dict = {
            k: np.asarray(df_in[k]).reshape([len(df_in), 1, 1])
            for k in df_in
            if k in input_names
        }

        if Graph is not None and isinstance(g_, Graph):
            out_dict = {
                t.name: v
                for t, v in g_.run(feed_dict=feed_dict).items()
                if isinstance(t, Named)
            }
        else:
            out_dict = g_.run(feed_dict)

        df_out = pd.DataFrame(
            data={
                k: v.reshape([len(df_in)])
                for k, v in out_dict.items()
            },
            index=df_in.index
        )
        del out_dict
        del df_in

        return df_out

    # compute the final result
    if reset_every_day:
        ret = []
        for df_day in split_by_day(df):
            g_reset_()
            ret.append(f(df_day))
        if ret:
            return pd.concat(ret, axis=0)
    else:
        return f(df)
