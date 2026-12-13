from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_find_outcome(self):
        self.before(3)
        result = run(self.path, 'find', {'lookup': 'q', 'student': 'S', 'day': 40})
        for column, expected in {'pending': {'G': ['成绩单']}}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'matches', 'q'))

    def test_matches_filter(self):
        self.before(4)
        items = query(self.path, 'matches', criteria={'lookup': 'q'})
        self.assertEqual(1, items['total'])
        self.assertEqual('q', items['items'][0]['lookup'])

    def test_find_idempotent_retry(self):
        self.before(3)
        body = {'lookup': 'q', 'student': 'S', 'day': 40}
        result = run(self.path, 'find', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'find', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_find_stale_write(self):
        self.before(4)
        self.denied('find', {'lookup': 'q', 'student': 'S', 'day': 40}, 'outdated', expected=0)

    def test_matches_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'matches', 'q')
        versions = query(self.path, 'matches', 'q', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_lookup(self):
        self.before(3)
        body = {'lookup': 'q', 'student': 'S', 'day': 40}
        del body['lookup']
        self.denied('find', body, 'missing')

    def test_ineligible_after_4(self):
        self.before(4)
        self.denied('find', {'lookup': 'y', 'student': 'X', 'day': 42}, 'ineligible')

    def test_lookup_frozen_after_4(self):
        self.before(4)
        self.denied('find', {'lookup': 'q', 'student': 'S', 'day': 43}, 'lookup_frozen')
