__all__ = ['ObjectDict']


class ObjectDict(dict):
    def __getattr__(self, name):
        if name in self:
            return self[name]
        else:
            return object.__getattribute__(self, name)
