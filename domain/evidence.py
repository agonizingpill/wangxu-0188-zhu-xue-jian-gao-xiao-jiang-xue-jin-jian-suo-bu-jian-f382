"""材料补交复核的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class EvidenceRecord:
    file_id: str
    student: str
    document: str
    accepted: bool
    explanation: str
    student_rev: int
    rev: int

    identity = 'file_id'
    schema = """
CREATE TABLE IF NOT EXISTS "evidence" (
    "file_id" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("file_id")) > 0),
    "student" TEXT NOT NULL CHECK(length(trim("student")) > 0),
    "document" TEXT NOT NULL CHECK(length(trim("document")) > 0),
    "accepted" INTEGER NOT NULL CHECK("accepted" IN (0, 1)),
    "explanation" TEXT NOT NULL CHECK(length(trim("explanation")) > 0),
    "student_rev" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "evidence_student" ON "evidence"("student", "file_id");
CREATE INDEX IF NOT EXISTS "evidence_document" ON "evidence"("document", "file_id");
CREATE INDEX IF NOT EXISTS "evidence_explanation" ON "evidence"("explanation", "file_id");
"""

    def __post_init__(self):
        self.file_id = check('file_id', self.file_id, str)
        self.student = check('student', self.student, str)
        self.document = check('document', self.document, str)
        self.accepted = check('accepted', self.accepted, bool)
        self.explanation = check('explanation', self.explanation, str)
        self.student_rev = check('student_rev', self.student_rev, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.file_id, 'different_record')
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
            self.file_id,
            self.student,
            self.document,
            self.accepted,
            self.explanation,
            self.student_rev,
            self.rev,
        )
        db.execute('''
            INSERT INTO "evidence" ("file_id", "student", "document", "accepted", "explanation", "student_rev", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("file_id") DO UPDATE SET
                "student" = excluded."student",
                "document" = excluded."document",
                "accepted" = excluded."accepted",
                "explanation" = excluded."explanation",
                "student_rev" = excluded."student_rev",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            file_id=row['file_id'],
            student=row['student'],
            document=row['document'],
            accepted=bool(row['accepted']),
            explanation=row['explanation'],
            student_rev=row['student_rev'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "evidence" WHERE "file_id" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "evidence" ORDER BY "file_id"')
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
        source = ' FROM "evidence" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "file_id" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
