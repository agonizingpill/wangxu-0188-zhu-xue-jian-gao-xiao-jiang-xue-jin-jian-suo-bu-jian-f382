"""在籍资格。业务写入与关联状态变更共享一个事务。"""

from domain.students import StudentsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'students'
COMMAND = 'enrol'
TITLE = '在籍资格'
INPUTS = {
    'student': 'str',
    'major': 'str',
    'grade': 'str',
    'score': 'int',
    'enrolled': 'bool',
}
OUTPUTS = []


def apply(_u, body):
    shape(body, INPUTS)
    student = check('student', body['student'], str)
    major = check('major', body['major'], str)
    grade = check('grade', body['grade'], str)
    score = check('score', body['score'], int)
    enrolled = check('enrolled', body['enrolled'], bool)

    old = _u.one(TABLE, student)
    require(grade in ('1', '2', '3', '4') and major != '*', 'bad_enrolment')
    require(0 <= score <= 100, 'bad_score')
    if old:
        require(int(grade) >= int(old['grade']), 'grade_regression')
    return _u.save(TABLE, {
        'student': student,
        'major': major,
        'grade': grade,
        'score': score,
        'enrolled': enrolled,
    })
