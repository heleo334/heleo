from pathlib import Path
import importlib.util
import unittest

script = Path(__file__).resolve().parents[1] / 'scripts' / 'precut.py'
spec = importlib.util.spec_from_file_location('precut', script)

def record(source, end, **fields):
    return dict(source=source, start=0, end=end, category='学员反应',
                subcategory='抬头听讲', subject='坐姿学员', action='抬头', **fields)

class PlanTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(script.is_file(), 'Reusable precut entry point is missing')
        self.precut = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.precut)
        self.catalog = {'短.mp4': {'duration': 2.2}, '长.MOV': {'duration': 10.0}}

    def test_one_cut_per_source_and_short_source_exception(self):
        clips = self.precut.validate_plan(
            [record('短.mp4', 1.95), record('长.MOV', 4.2)], self.catalog, 3, 5)
        self.assertEqual([item['duration'] for item in clips], [1.95, 4.2])

    def test_duplicate_missing_and_out_of_range(self):
        choices = [
            [record('短.mp4', 1.95), record('短.mp4', 1.95)],
            [record('短.mp4', 1.95)],
            [record('短.mp4', 2.3), record('长.MOV', 4.2)],
            [record('短.mp4', 1.95), record('长.MOV', 2.0)],
            [record('短.mp4', 1.95), record('../outside.mp4', 4.2)],
        ]
        for rows in choices:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.precut.validate_plan(rows, self.catalog, 3, 5)

    def test_explicit_unusable_source_still_has_a_row(self):
        clips = self.precut.validate_plan(
            [dict(source='短.mp4', skip_reason='全段失焦'), record('长.MOV', 4.2)], self.catalog, 3, 5)
        self.assertEqual(clips[0]['skip_reason'], '全段失焦')

if __name__=='__main__':
    unittest.main()
