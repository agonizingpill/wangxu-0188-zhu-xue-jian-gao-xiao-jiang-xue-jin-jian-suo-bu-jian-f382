"""材料补交复核。业务写入与关联状态变更共享一个事务。"""

from domain.evidence import EvidenceRecord as Model
from runtime.validation import require, shape, check

TABLE = 'evidence'
COMMAND = 'review'
TITLE = '材料补交复核'
INPUTS = {
    'file_id': 'str',
    'student': 'str',
    'document': 'str',
    'accepted': 'bool',
    'explanation': 'str',
}
OUTPUTS = ['student_rev']


def apply(_u, body):
    shape(body, INPUTS)
    file_id = check('file_id', body['file_id'], str)
    student = check('student', body['student'], str)
    document = check('document', body['document'], str)
    accepted = check('accepted', body['accepted'], bool)
    explanation = check('explanation', body['explanation'], str)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, file_id)
    x = one('students', student)
    require(x and x['enrolled'], 'inactive_student')
    require(any((document in g['documents'] for g in rows('grants'))), 'unlisted_doc')
    require(not old or (old['student'], old['document']) == (student, document), 'file_owner')
    require(not any((e['student'] == student and e['document'] == document and (e['file_id'] != file_id) for e in rows('evidence'))), 'update_existing_file')
    student_rev = x['rev']
    return _u.save(TABLE, {
        'file_id': file_id,
        'student': student,
        'document': document,
        'accepted': accepted,
        'explanation': explanation,
        'student_rev': student_rev,
    })
