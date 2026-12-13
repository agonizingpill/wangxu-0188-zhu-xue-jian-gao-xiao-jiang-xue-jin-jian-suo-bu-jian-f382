from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_enrol_outcome(self):
        self.before(1)
        result = run(self.path, 'enrol', {'student': 'S', 'major': '水利', 'grade': '2', 'score': 83, 'enrolled': True})
        for column, expected in {'score': 83}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'students', 'S'))

    def test_students_filter(self):
        self.before(2)
        items = query(self.path, 'students', criteria={'student': 'S'})
        self.assertEqual(1, items['total'])
        self.assertEqual('S', items['items'][0]['student'])

    def test_enrol_idempotent_retry(self):
        self.before(1)
        body = {'student': 'S', 'major': '水利', 'grade': '2', 'score': 83, 'enrolled': True}
        result = run(self.path, 'enrol', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'enrol', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_enrol_stale_write(self):
        self.before(2)
        self.denied('enrol', {'student': 'S', 'major': '水利', 'grade': '2', 'score': 83, 'enrolled': True}, 'outdated', expected=0)

    def test_students_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'students', 'S')
        versions = query(self.path, 'students', 'S', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_student(self):
        self.before(1)
        body = {'student': 'S', 'major': '水利', 'grade': '2', 'score': 83, 'enrolled': True}
        del body['student']
        self.denied('enrol', body, 'missing')

    def test_grade_regression_after_2(self):
        self.before(2)
        self.denied('enrol', {'student': 'S', 'major': '水利', 'grade': '1', 'score': 88, 'enrolled': True}, 'grade_regression')
