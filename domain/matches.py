"""资助缺件检索的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class MatchesRecord:
    lookup: str
    student: str
    day: int
    picks: list
    pending: dict
    versions: dict
    student_rev: int
    rev: int

    identity = 'lookup'
    schema = """
CREATE TABLE IF NOT EXISTS "matches" (
    "lookup" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("lookup")) > 0),
    "student" TEXT NOT NULL CHECK(length(trim("student")) > 0),
    "day" INTEGER NOT NULL,
    "picks" TEXT NOT NULL CHECK(json_valid("picks") AND json_type("picks") = 'array'),
    "pending" TEXT NOT NULL CHECK(json_valid("pending") AND json_type("pending") = 'object'),
    "versions" TEXT NOT NULL CHECK(json_valid("versions") AND json_type("versions") = 'object'),
    "student_rev" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "matches_student" ON "matches"("student", "lookup");
"""

    def __post_init__(self):
        self.lookup = check('lookup', self.lookup, str)
        self.student = check('student', self.student, str)
        self.day = check('day', self.day, int)
        self.picks = check('picks', self.picks, list)
        self.pending = check('pending', self.pending, dict)
        self.versions = check('versions', self.versions, dict)
        self.student_rev = check('student_rev', self.student_rev, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.lookup, 'different_record')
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
            self.lookup,
            self.student,
            self.day,
            encode(self.picks),
            encode(self.pending),
            encode(self.versions),
            self.student_rev,
            self.rev,
        )
        db.execute('''
            INSERT INTO "matches" ("lookup", "student", "day", "picks", "pending", "versions", "student_rev", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("lookup") DO UPDATE SET
                "student" = excluded."student",
                "day" = excluded."day",
                "picks" = excluded."picks",
                "pending" = excluded."pending",
                "versions" = excluded."versions",
                "student_rev" = excluded."student_rev",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            lookup=row['lookup'],
            student=row['student'],
            day=row['day'],
            picks=decode(row['picks']),
            pending=decode(row['pending']),
            versions=decode(row['versions']),
            student_rev=row['student_rev'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "matches" WHERE "lookup" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "matches" ORDER BY "lookup"')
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
        source = ' FROM "matches" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "lookup" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
