"""申报封装的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class SubmissionsRecord:
    application: str
    lookup: str
    grant_id: str
    day: int
    student: str
    files: dict
    amount: int
    rev: int

    identity = 'application'
    schema = """
CREATE TABLE IF NOT EXISTS "submissions" (
    "application" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("application")) > 0),
    "lookup" TEXT NOT NULL CHECK(length(trim("lookup")) > 0),
    "grant_id" TEXT NOT NULL CHECK(length(trim("grant_id")) > 0),
    "day" INTEGER NOT NULL,
    "student" TEXT NOT NULL CHECK(length(trim("student")) > 0),
    "files" TEXT NOT NULL CHECK(json_valid("files") AND json_type("files") = 'object'),
    "amount" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "submissions_lookup" ON "submissions"("lookup", "application");
CREATE INDEX IF NOT EXISTS "submissions_grant_id" ON "submissions"("grant_id", "application");
"""

    def __post_init__(self):
        self.application = check('application', self.application, str)
        self.lookup = check('lookup', self.lookup, str)
        self.grant_id = check('grant_id', self.grant_id, str)
        self.day = check('day', self.day, int)
        self.student = check('student', self.student, str)
        self.files = check('files', self.files, dict)
        self.amount = check('amount', self.amount, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.application, 'different_record')
            require(previous['rev'] + 1 == self.rev, 'revision_gap')
        else:
            require(self.rev == 1, 'no_predecessor')
        before = previous or {}
        changes = {}
        for field, value in self.as_record().items():
            if field in ('rev', self.identity):
                continue
            if field not in before or before[field] != value:
                changes[field] = {'from': before.get(field), 'to': value}
        return changes

    def write(self, db):
        parameters = (
            self.application,
            self.lookup,
            self.grant_id,
            self.day,
            self.student,
            encode(self.files),
            self.amount,
            self.rev,
        )
        db.execute('''
            INSERT INTO "submissions" ("application", "lookup", "grant_id", "day", "student", "files", "amount", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("application") DO UPDATE SET
                "lookup" = excluded."lookup",
                "grant_id" = excluded."grant_id",
                "day" = excluded."day",
                "student" = excluded."student",
                "files" = excluded."files",
                "amount" = excluded."amount",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            application=row['application'],
            lookup=row['lookup'],
            grant_id=row['grant_id'],
            day=row['day'],
            student=row['student'],
            files=decode(row['files']),
            amount=row['amount'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "submissions" WHERE "application" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "submissions" ORDER BY "application"')
        return [cls.unpack(item) for item in cursor]

    @classmethod
    def select(cls, db, criteria, limit, offset):
        kinds = {column.name: column.type for column in fields(cls)}
        clauses = []
        parameters = []
        require(type(criteria) is dict, 'invalid_filter')
        for name, raw in criteria.items():
            require(name in kinds, 'unknown_filter', name)
            kind = kinds[name]
            value = check(name, raw, kind)
            if kind in (dict, list):
                value = encode(value)
            clauses.append(f'"{name}" = ?')
            parameters.append(value)
        condition = ' AND '.join(clauses) or '1'
        source = ' FROM "submissions" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "application" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
