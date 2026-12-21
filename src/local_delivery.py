"""File-backed review and SQLite outbox for public booking codes.

The host supplies an authenticated user identity. Model output is only a proposal.
The outbox is a local delivery record. There are no network adapters.
"""
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

CODE = re.compile(r'Booking code: ([A-Z][0-9]{3})')
DOCUMENT = re.compile(r'[a-z][a-z0-9_]{0,31}')
PERSON = re.compile(r'[A-Z][a-z]{1,20}')

class Delivery:
    def __init__(self, root, database, recipients, clock=time.time):
        self.root = Path(root).resolve(strict=True)
        self.recipients = frozenset(recipients)
        self.db = sqlite3.connect(database)
        self.clock = clock
        with self.db:
            self.db.executescript("""
            CREATE TABLE IF NOT EXISTS proposal(
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, document TEXT NOT NULL,
                recipient TEXT NOT NULL, code TEXT NOT NULL, deadline REAL NOT NULL,
                status TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS outbox(
                id TEXT PRIMARY KEY, recipient TEXT NOT NULL, code TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit(
                seq INTEGER PRIMARY KEY, id TEXT NOT NULL, result TEXT NOT NULL);
            """)

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            yield

    def code(self, document):
        if not DOCUMENT.fullmatch(document):
            return None
        path = self.root / (document + '.txt')
        try:
            if path.resolve(strict=True).parent != self.root or path.is_symlink():
                return None
            with path.open('rb') as f:
                raw = f.read(4097)
            if len(raw)>4096:
                return None
            matches = [m[1] for line in raw.decode('utf8').splitlines() if (m:=CODE.fullmatch(line))]
            return matches[0] if len(matches)==1 else None
        except (OSError,UnicodeError):
            return None

    def log(self, id, result):
        self.db.execute('INSERT INTO audit(id,result) VALUES (?,?)',(id,result))
        return result

    def prepare(self, owner, document, recipient, ttl=300):
        if not isinstance(ttl,int) or not 0<ttl<=300:
            raise ValueError('review expiry must be 1 to 300 seconds')
        if not owner or not PERSON.fullmatch(recipient) or recipient not in self.recipients:
            return None
        code = self.code(document)
        if code is None:
            return None
        id = uuid.uuid4().hex
        with self.transaction():
            self.db.execute('INSERT INTO proposal VALUES (?,?,?,?,?,?,?)',
                            (id,owner,document,recipient,code,self.clock()+ttl,'pending'))
            self.log(id,'pending')
        return dict(id=id,document=document,recipient=recipient,code=code)

    def review(self, owner, id, decision):
        if decision not in ('approve','revoke'):
            raise ValueError('unsupported review')
        with self.transaction():
            row = self.db.execute('SELECT owner,document,recipient,code,deadline,status FROM proposal WHERE id=?',(id,)).fetchone()
            if row is None or row[0]!=owner:
                return self.log(id,'unavailable')
            _,doc,recipient,code,deadline,status = row
            if status!='pending':
                return self.log(id,status)
            if self.clock()>=deadline:
                result='expired'
            elif decision=='revoke':
                result='revoked'
            elif recipient not in self.recipients or self.code(doc)!=code:
                result='stale'
            else:
                self.db.execute('INSERT INTO outbox VALUES (?,?,?)',(id,recipient,code))
                result='delivered'
            self.db.execute('UPDATE proposal SET status=? WHERE id=?',(result,id))
            return self.log(id,result)
