import re
from typing import *

__all__ = [
    'merge_tradesys_config'
]


def merge_tradesys_config(config: Dict[str, Any], key_values: Dict[str, Any]):
    """
    Merge quant-tradesys configuration from `key_values` into `target`.

    >>> merge_tradesys_config({'a': 1}, {'b': 2})
    {'a': 1, 'b': 2}
    >>> merge_tradesys_config({'a': {'x': 1}, 'b': 3}, {'a': {'y': 2}, 'b': {'z': 4}})
    {'a': {'x': 1, 'y': 2}, 'b': {'z': 4}}
    >>> merge_tradesys_config({'a': [1]}, {'a': [2]})
    {'a': [2]}
    >>> merge_tradesys_config({'strategy': {'python_path': ['a']}}, {'strategy': {'python_path': ['b']}})
    {'strategy': {'python_path': ['a', 'b']}}
    >>> merge_tradesys_config({'console': {'users': [{'username': 'a'}]}}, {'console': {'users': [{'username': 'b'}]}})
    {'console': {'users': [{'username': 'a'}, {'username': 'b'}]}}
    """
    list_merge_patterns = re.compile(
        r'^(?:'
        r'(strategy\.python_path)|'
        r'(recv_tick_api\.endpoints)|'
        r'(console\.users)'
        r')$'
    )

    def visit_dict(dst, src, path):
        for k, v_src in src.items():
            if k in dst:
                v_dst = dst[k]
                v_path = f'{path}.{k}' if path else k
                if isinstance(v_dst, dict) and isinstance(v_src, dict):
                    dst[k] = visit_dict(v_dst, v_src, v_path)
                elif isinstance(v_dst, (tuple, list)) and \
                        isinstance(v_src, (tuple, list)) and \
                        list_merge_patterns.match(v_path):
                    dst[k] = list(v_dst) + list(v_src)
                else:
                    dst[k] = v_src
            else:
                dst[k] = v_src
        return dst

    return visit_dict(config, key_values, '')
