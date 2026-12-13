"""资助条件入索。业务写入与关联状态变更共享一个事务。"""

from domain.grants import GrantsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'grants'
COMMAND = 'announce'
TITLE = '资助条件入索'
INPUTS = {
    'grant_id': 'str',
    'majors': 'list',
    'grades': 'list',
    'min_score': 'int',
    'documents': 'list',
    'closes': 'int',
    'yuan': 'int',
}
OUTPUTS = ['buckets']


def apply(_u, body):
    shape(body, INPUTS)
    grant_id = check('grant_id', body['grant_id'], str)
    majors = check('majors', body['majors'], list)
    grades = check('grades', body['grades'], list)
    min_score = check('min_score', body['min_score'], int)
    documents = check('documents', body['documents'], list)
    closes = check('closes', body['closes'], int)
    yuan = check('yuan', body['yuan'], int)
    rows = _u.rows
    old = _u.one(TABLE, grant_id)
    require(majors and grades and documents, 'incomplete_policy')
    require(not old or not any((a['grant_id'] == grant_id for a in rows('submissions'))), 'has_submissions')
    require(all((g in {'1', '2', '3', '4'} for g in grades)), 'bad_grade')
    require(0 <= min_score <= 100 and closes > 0 and (yuan > 0), 'bad_limits')
    require(len(set(documents)) == len(documents), 'duplicate_evidence')
    buckets = sorted({'major/' + m for m in majors} | {'grade/' + g for g in grades})
    return _u.save(TABLE, {
        'grant_id': grant_id,
        'majors': majors,
        'grades': grades,
        'min_score': min_score,
        'documents': documents,
        'closes': closes,
        'yuan': yuan,
        'buckets': buckets,
    })
