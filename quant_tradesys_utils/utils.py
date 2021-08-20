import re

__all__ = [
    'ObjectDict',
    'getVTSymbolPrefix'
]


class ObjectDict(dict):
    def __getattr__(self, name):
        if name in self:
            return self[name]
        else:
            return object.__getattribute__(self, name)


def getVTSymbolPrefix(vtSymbol):
    m = re.match(f'^([A-Za-z]+).*', vtSymbol)
    if m:
        return m.group(1)
    return vtSymbol
