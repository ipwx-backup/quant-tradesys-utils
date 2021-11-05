import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from typing import *

import msgpack
# import orjson as json
import snappy
import ujson as json

__all__ = [
    'KeyType',
    'SqliteKeyValueDB',
    'EnhancedSqliteKeyValueDB',
    'FileKeyValueDB'
]


_b = lambda s: s.encode('utf-8') if isinstance(s, str) else s
_t = lambda s: s.decode('utf-8') if isinstance(s, bytes) else s
_json_loads = lambda cnt: json.loads(cnt)
_msgpack_loads = msgpack.loads
_json_dumps = lambda obj: _b(json.dumps(obj))
_msgpack_dumps = msgpack.dumps

KeyType = Union[str, bytes, date]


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

    @staticmethod
    def _decode(cnt, is_vec=False):
        cnt = snappy.decompress(cnt)
        if len(cnt) < 4 or cnt[:3] != b'\x7f\x91\x23':
            raise ValueError('Value malformed')
        mode = int(cnt[3])
        if mode == 1:
            payload = _msgpack_loads(cnt[4:])
        elif mode == 2:
            payload = _json_loads(cnt[4:])
        elif mode == 3:  # bytes to str
            payload = cnt[4:].decode('utf-8')
            is_vec = False
        if is_vec:
            fields = payload['fields']
            payload = [{f: o[i] for i, f in enumerate(fields)} for o in payload['items']]
        return payload

    @staticmethod
    def _encode(obj, serializer='json'):
        if serializer == 'msgpack':
            s = b'\x7f\x91\x23\x01' + _msgpack_dumps(obj)
        elif serializer == 'json':
            s = b'\x7f\x91\x23\x02' + _json_dumps(obj)
        elif serializer == 'raw':
            s = b'\x7f\x91\x23\x03' + bytes(obj, encoding='utf-8')
        return snappy.compress(s)

    def getKeys(self) -> List[str]:
        raise NotImplementedError()

    def getDays(self) -> List[date]:
        return [datetime.strptime(k, '%Y-%m-%d').date() for k in self.getKeys()]

    def getValue(self, key: KeyType) -> Optional[bytes]:
        raise NotImplementedError()

    def putValue(self, key: KeyType, value: Union[str, bytes]):
        raise NotImplementedError()

    def loadObject(self, key: KeyType):
        return self._decode(self.getValue(key), False)

    def storeObject(self, key: KeyType, obj: Any):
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

    def getValue(self, key: KeyType) -> Optional[bytes]:
        if isinstance(key, date):
            key = datetime.strftime(key, '%Y-%m-%d')
        if isinstance(key, bytes):
            key = key.decode('utf-8')

        p = os.path.join(self.path, f'{key}.bin')
        if os.path.isfile(p):
            with open(p, 'rb') as f:
                return f.read()

    def putValue(self, key: KeyType, value: Union[str, bytes]):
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

    def _keyToBytes(self, key):
        if isinstance(key, date):
            key = datetime.strftime(key, '%Y-%m-%d')
        if isinstance(key, str):
            key = key.encode('utf-8')
        return key

    def getKeys(self) -> List[str]:
        _s = lambda s: s.decode('utf-8') if isinstance(s, bytes) else s
        with self._scoped_cursor() as cur:
            return [
                _s(row[0])
                for row in cur.execute(
                    f'SELECT "key" FROM "{self.table_name}" ORDER BY "key" ASC'
                )
            ]

    def getValue(self, key: KeyType) -> Optional[bytes]:
        key = self._keyToBytes(key)
        with self._scoped_cursor() as cur:
            cur.execute(
                f'SELECT "value" FROM "{self.table_name}" WHERE "key" = :k',
                {'k': key}
            )
            row = cur.fetchone()
            if row is not None:
                return row[0]

    def getRangeValues(self,
                       start: KeyType,
                       end: KeyType,
                       return_keys: bool = False
                       ) -> Union[List[str], List[bytes]]:
        _s = lambda s: s.decode('utf-8') if isinstance(s, bytes) else s
        start = self._keyToBytes(start)
        end = self._keyToBytes(end)
        res = []
        with self._scoped_cursor() as cur:
            select_cols = '"key", "value"' if return_keys else '"value"'
            cur.execute(
                f'''
                    SELECT {select_cols} FROM "{self.table_name}"
                    WHERE "key" >= :key_start and "key" <= :key_end
                    ORDER BY "key" ASC
                ''',
                {
                    'key_start': start,
                    'key_end': end,
                }
            )
            if return_keys:
                for row in cur:
                    res.append((_s(row[0]), row[1]))
            else:
                for row in cur:
                    res.append(row[0])
        return res

    def putValue(self, key: KeyType, value: Union[str, bytes]):
        key = self._keyToBytes(key)
        if isinstance(value, str):
            value = value.encode('utf-8')

        with self._scoped_cursor() as cur:
            cur.execute(
                f'INSERT OR REPLACE INTO "{self.table_name}" ("key", "value") VALUES (:k, :v)',
                {'k': key, 'v': value}
            )
            self.conn.commit()

    def putValues(self, keys: Sequence[KeyType], values: Sequence[bytes]):
        to_insert = []
        for key, value in zip(keys, values):
            to_insert.append((
                self._keyToBytes(key),
                value
            ))

        with self._scoped_cursor() as cur:
            cur.executemany(
                f'INSERT OR REPLACE INTO "{self.table_name}" ("key", "value") VALUES (?, ?);',
                to_insert
            )
            self.conn.commit()


class EnhancedSqliteKeyValueDB(SqliteKeyValueDB):
    """
    Enhanced SqliteKeyValueDB with batch load/save
    and version management.
    """
    def __init__(self, path: str, table_name: str='data', version: Optional[str] = None):
        super().__init__(path, self.switch_table(table_name, version))
        self.version = version

    def switch_table(self, table_name, version: Optional[str] = None):
        self.table_name = table_name+f'_{version}' if version is not None else table_name
        return self.table_name

    def open(self, auto_create=True):
        parent_dir = os.path.split(os.path.abspath(self.path))[0]
        if not os.path.isdir(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.text_factory = bytes
        if not auto_create:
            return
        with self._scoped_cursor() as cur:
            cur.execute(
                f'CREATE TABLE IF NOT EXISTS "{self.table_name}" ('
                '  "key" VARCHAR PRIMARY KEY,'
                '  "value" BLOB'
                ');'
            )
            self.conn.commit()

    def create(self):
        with self._scoped_cursor() as cur:
            cur.execute(
                f'CREATE TABLE IF NOT EXISTS "{self.table_name}" ('
                '  "key" VARCHAR PRIMARY KEY,'
                '  "value" BLOB'
                ');'
            )
            self.conn.commit()

    def getVersion(self) -> str:
        return self.version

    def clear(self):
        with self._scoped_cursor() as cur:
            sql_string = f'DROP TABLE IF EXISTS "{self.table_name}";'
            cur.execute(sql_string)
            self.conn.commit()
