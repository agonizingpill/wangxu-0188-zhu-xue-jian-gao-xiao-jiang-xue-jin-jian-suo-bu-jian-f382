"""资助条件入索的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class GrantsRecord:
    grant_id: str
    majors: list
    grades: list
    min_score: int
    documents: list
    closes: int
    yuan: int
    buckets: list
    rev: int

    identity = 'grant_id'
    schema = """
CREATE TABLE IF NOT EXISTS "grants" (
    "grant_id" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("grant_id")) > 0),
    "majors" TEXT NOT NULL CHECK(json_valid("majors") AND json_type("majors") = 'array'),
    "grades" TEXT NOT NULL CHECK(json_valid("grades") AND json_type("grades") = 'array'),
    "min_score" INTEGER NOT NULL,
    "documents" TEXT NOT NULL CHECK(json_valid("documents") AND json_type("documents") = 'array'),
    "closes" INTEGER NOT NULL,
    "yuan" INTEGER NOT NULL,
    "buckets" TEXT NOT NULL CHECK(json_valid("buckets") AND json_type("buckets") = 'array'),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);

"""

    def __post_init__(self):
        self.grant_id = check('grant_id', self.grant_id, str)
        self.majors = check('majors', self.majors, list)
        self.grades = check('grades', self.grades, list)
        self.min_score = check('min_score', self.min_score, int)
        self.documents = check('documents', self.documents, list)
        self.closes = check('closes', self.closes, int)
        self.yuan = check('yuan', self.yuan, int)
        self.buckets = check('buckets', self.buckets, list)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.grant_id, 'different_record')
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
            self.grant_id,
            encode(self.majors),
            encode(self.grades),
            self.min_score,
            encode(self.documents),
            self.closes,
            self.yuan,
            encode(self.buckets),
            self.rev,
        )
        db.execute('''
            INSERT INTO "grants" ("grant_id", "majors", "grades", "min_score", "documents", "closes", "yuan", "buckets", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("grant_id") DO UPDATE SET
                "majors" = excluded."majors",
                "grades" = excluded."grades",
                "min_score" = excluded."min_score",
                "documents" = excluded."documents",
                "closes" = excluded."closes",
                "yuan" = excluded."yuan",
                "buckets" = excluded."buckets",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            grant_id=row['grant_id'],
            majors=decode(row['majors']),
            grades=decode(row['grades']),
            min_score=row['min_score'],
            documents=decode(row['documents']),
            closes=row['closes'],
            yuan=row['yuan'],
            buckets=decode(row['buckets']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "grants" WHERE "grant_id" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "grants" ORDER BY "grant_id"')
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
        source = ' FROM "grants" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "grant_id" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
