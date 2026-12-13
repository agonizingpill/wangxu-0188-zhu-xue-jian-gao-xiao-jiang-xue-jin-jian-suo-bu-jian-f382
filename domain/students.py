"""在籍资格的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class StudentsRecord:
    student: str
    major: str
    grade: str
    score: int
    enrolled: bool
    rev: int

    identity = 'student'
    schema = """
CREATE TABLE IF NOT EXISTS "students" (
    "student" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("student")) > 0),
    "major" TEXT NOT NULL CHECK(length(trim("major")) > 0),
    "grade" TEXT NOT NULL CHECK(length(trim("grade")) > 0),
    "score" INTEGER NOT NULL,
    "enrolled" INTEGER NOT NULL CHECK("enrolled" IN (0, 1)),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "students_major" ON "students"("major", "student");
CREATE INDEX IF NOT EXISTS "students_grade" ON "students"("grade", "student");
"""

    def __post_init__(self):
        self.student = check('student', self.student, str)
        self.major = check('major', self.major, str)
        self.grade = check('grade', self.grade, str)
        self.score = check('score', self.score, int)
        self.enrolled = check('enrolled', self.enrolled, bool)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.student, 'different_record')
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
            self.student,
            self.major,
            self.grade,
            self.score,
            self.enrolled,
            self.rev,
        )
        db.execute('''
            INSERT INTO "students" ("student", "major", "grade", "score", "enrolled", "rev")
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT("student") DO UPDATE SET
                "major" = excluded."major",
                "grade" = excluded."grade",
                "score" = excluded."score",
                "enrolled" = excluded."enrolled",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            student=row['student'],
            major=row['major'],
            grade=row['grade'],
            score=row['score'],
            enrolled=bool(row['enrolled']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "students" WHERE "student" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "students" ORDER BY "student"')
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
        source = ' FROM "students" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "student" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
