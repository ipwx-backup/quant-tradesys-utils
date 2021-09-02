import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from typing import *

import msgpack
import snappy
import ujson

__all__ = [
    'SqliteKeyValueDB',
    'FileKeyValueDB',
]


_json_loads = lambda cnt: ujson.loads(cnt.decode('utf-8'))
_msgpack_loads = msgpack.loads
_json_dumps = lambda obj: ujson.dumps(obj).encode('utf-8')
_msgpack_dumps = msgpack.dumps


class KeyValueDB(object):

    def __init__(self, path: str):
        self.path = os.path.abspath(path)

    def open(self):
        raise NotImplementedError()

    def close(self):
        raise NotImplementedError()

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def _decode(self, cnt, is_vec=False):
        cnt = snappy.decompress(cnt)
        if len(cnt) < 4 or cnt[:3] != b'\x7f\x91\x23':
            raise ValueError('Value malformed')
        mode = int(cnt[3])
        if mode == 1:
            payload = _msgpack_loads(cnt[4:])
        else:
            payload = _json_loads(cnt[4:])
        if is_vec:
            fields = payload['fields']
            payload = [{f: o[i] for i, f in enumerate(fields)} for o in payload['items']]
        return payload

    def _encode(self, obj, serializer='json'):
        if serializer == 'msgpack':
            s = b'\x7f\x91\x23\x01' + _msgpack_dumps(obj)
        else:
            s = b'\x7f\x91\x23\x02' + _json_dumps(obj)
        return snappy.compress(s)

    def getKeys(self) -> List[str]:
        raise NotImplementedError()

    def getValue(self, key: Union[str, bytes, date]) -> Optional[bytes]:
        raise NotImplementedError()

    def putValue(self, key: Union[str, bytes, date], value: Union[str, bytes]):
        raise NotImplementedError()

    def loadObject(self, key: Union[str, bytes, date]):
        return self._decode(self.getValue(key), False)

    def storeObject(self, key: Union[str, bytes, date], obj: Any):
        return self.putValue(key, self._encode(obj, 'json'))


class FileKeyValueDB(KeyValueDB):

    def open(self):
        pass

    def close(self):
        pass

    def getKeys(self) -> List[str]:
        r = []
        for name in os.listdir(self.path):
            if name.endswith('.bin'):
                r.append(name[:-4])
        r.sort()
        return r

    def getValue(self, key: Union[str, bytes, date]) -> Optional[bytes]:
        if isinstance(key, date):
            key = datetime.strftime(key, '%Y-%m-%d')
        if isinstance(key, bytes):
            key = key.decode('utf-8')

        p = os.path.join(self.path, f'{key}.bin')
        if os.path.isfile(p):
            with open(p, 'rb') as f:
                return f.read()

    def putValue(self, key: Union[str, bytes, date], value: Union[str, bytes]):
        if isinstance(key, date):
            key = datetime.strftime(key, '%Y-%m-%d')
        if isinstance(key, bytes):
            key = key.decode('utf-8')
        if isinstance(value, str):
            value = value.encode('utf-8')

        p = os.path.join(self.path, f'{key}.bin')
        parent_dir = os.path.split(p)[0]
        if not os.path.isdir(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)
        with open(p, 'wb') as f:
            f.write(value)


class SqliteKeyValueDB(KeyValueDB):

    conn = None
    table_name: str

    def __init__(self, path: str, table_name: str = 'data'):
        super().__init__(path)
        self.table_name = table_name

    def open(self):
        parent_dir = os.path.split(os.path.abspath(self.path))[0]
        if not os.path.isdir(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.text_factory = bytes
        with self._scoped_cursor() as cur:
            cur.execute(
                f'CREATE TABLE IF NOT EXISTS "{self.table_name}" ('
                '  "key" VARCHAR PRIMARY KEY,'
                '  "value" BLOB'
                ');'
            )
            self.conn.commit()

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    @contextmanager
    def _scoped_cursor(self):
        cur = self.conn.cursor()
        try:
            yield cur
        finally:
            cur.close()

    def getKeys(self) -> List[str]:
        _s = lambda s: s.decode('utf-8') if isinstance(s, bytes) else s
        with self._scoped_cursor() as cur:
            return [
                _s(row[0])
                for row in cur.execute(
                    f'SELECT "key" FROM "{self.table_name}" ORDER BY "key" ASC'
                )
            ]

    def getValue(self, key: Union[str, bytes, date]) -> Optional[bytes]:
        if isinstance(key, date):
            key = datetime.strftime(key, '%Y-%m-%d')
        if isinstance(key, str):
            key = key.encode('utf-8')

        with self._scoped_cursor() as cur:
            cur.execute(
                f'SELECT "value" FROM "{self.table_name}" WHERE "key" = :k',
                {'k': key}
            )
            row = cur.fetchone()
            if row is not None:
                return row[0]

    def putValue(self, key: Union[str, bytes, date], value: Union[str, bytes]):
        if isinstance(key, date):
            key = datetime.strftime(key, '%Y-%m-%d')
        if isinstance(key, str):
            key = key.encode('utf-8')
        if isinstance(value, str):
            value = value.encode('utf-8')

        with self._scoped_cursor() as cur:
            cur.execute(
                f'INSERT OR REPLACE INTO "{self.table_name}" ("key", "value") VALUES (:k, :v)',
                {'k': key, 'v': value}
            )
            self.conn.commit()
