"""Integration checks for Member 4's phase ordering and captured results."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from pipeline import run_program
from parsers.parser_osaid import tree_text


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {path.name: path.read_bytes() for path in (ROOT / 'data').glob('*.csv') if path.name != 'slr_table.csv'}

    def source(self, name):
        return (ROOT / 'tests' / 'semantic' / name).read_text(encoding='utf-8')

    def test_official_grades_values_table_and_bar(self):
        result = run_program(self.source('ok_grades.sift'), self.files)
        self.assertIsNone(result['stopped_at'])
        self.assertEqual(result['completed'], ['scanner', 'parser', 'checker', 'codegen', 'run'])
        text = [out['value'] for out in result['outputs'] if out['kind'] == 'text']
        self.assertEqual(text, ['Passed: 5 of 8', 'Average score of passing students: 78.4', 'Room to improve.'])
        table = next(out['value'] for out in result['outputs'] if out['kind'] == 'table')
        self.assertEqual(table['name'].tolist(), ['Huda', 'Amal', 'Lina', 'Dana', 'Khalid'])
        self.assertEqual(table['score'].tolist(), [91, 85, 77, 73, 66])
        chart = next(out['value'] for out in result['outputs'] if out['kind'] == 'chart')
        self.assertTrue(chart.startswith(b'\x89PNG'))

    def test_weather_values_and_line(self):
        result = run_program(self.source('ok_weather_line.sift'), self.files)
        self.assertIsNone(result['stopped_at'])
        self.assertEqual(result['outputs'][0]['value'], 'Highest temperature: 33')
        self.assertIn('Average rain per day: 3.7142857142857144', [o['value'] for o in result['outputs'] if o['kind'] == 'text'])
        self.assertEqual(next(o['title'] for o in result['outputs'] if o['kind'] == 'chart'), 'line: temperature by day')

    def test_block_branch_and_sort(self):
        result = run_program(self.source('ok_blocks.sift'), self.files)
        self.assertIsNone(result['stopped_at'])
        self.assertEqual(result['outputs'][0]['value'], 'Bonus: 144.0')
        self.assertEqual(result['outputs'][1]['value'], 'big')
        table = result['outputs'][2]['value']
        self.assertEqual(table['city'].tolist(), ['Abha', 'Dammam', 'Madinah', 'Jeddah', 'Makkah'])

    def test_lexical_error_stops_before_parser(self):
        with patch('pipeline.load_tables') as tables:
            result = run_program('analysis A\nshow $\nend', {})
        self.assertEqual(result['stopped_at'], 'scanner')
        tables.assert_not_called()
        self.assertFalse(result['trace'])

    def test_syntax_error_stops_before_checker(self):
        with patch('pipeline.check_program') as checker:
            result = run_program('analysis A\nkeep students score > 60\nend', {})
        self.assertEqual(result['stopped_at'], 'parser')
        self.assertIn('I expected where, but found score', result['syntax_error'])
        checker.assert_not_called()

    def test_semantic_errors_stop_before_generation(self):
        with patch('pipeline.generate_python') as generator:
            result = run_program(self.source('err_oops.sift'), self.files)
        self.assertEqual(result['stopped_at'], 'checker')
        self.assertEqual(len(result['semantic_errors']), 4)
        self.assertEqual([line for _, line in result['semantic_errors']], [4, 5, 6, 7])
        generator.assert_not_called()
        self.assertEqual(result['outputs'], [])

    def test_scope_and_type_errors(self):
        result = run_program(self.source('err_scope_and_types.sift'), self.files)
        self.assertEqual(result['stopped_at'], 'checker')
        self.assertEqual(len(result['semantic_errors']), 7)
        self.assertIn('bonus was never made', result['semantic_errors'][0][0])

    def test_missing_csv_message(self):
        result = run_program(self.source('ok_grades.sift'), {})
        self.assertEqual(result['stopped_at'], 'run')
        self.assertEqual(result['runtime_error'], 'students.csv was not found. Upload it with the CSV uploader.')

    def test_missing_column_message(self):
        result = run_program(self.source('ok_grades.sift'), {'students.csv': 'name,score\nAmal,85\n'})
        self.assertEqual(result['stopped_at'], 'run')
        self.assertEqual(result['runtime_error'], 'students.csv has no column called hours.')

    def test_division_by_zero_message(self):
        result = run_program('analysis A\nshow 1 / 0\nend', {})
        self.assertEqual(result['runtime_error'], 'Division by zero while running the program.')

    def test_parse_only_and_individual_driver(self):
        source = self.source('ok_grades.sift')
        team = run_program(source, {}, stop_after='parse')
        own = run_program(source, {}, parser_name='osaid', stop_after='parse')
        self.assertEqual(own['completed'], ['scanner', 'parser'])
        self.assertEqual(tree_text(team['tree']), tree_text(own['tree']))
        self.assertEqual(own['python_code'], '')

    def test_show_keeps_first_ten_rows(self):
        data = 'n\n' + '\n'.join(str(i) for i in range(15))
        source = 'analysis A\nload t from "n.csv" with (n number)\nshow t\nend'
        result = run_program(source, {'n.csv': data})
        self.assertIsNone(result['stopped_at'])
        self.assertEqual(len(result['outputs'][0]['value']), 10)
        self.assertEqual(result['outputs'][0]['rows'], 15)


if __name__ == '__main__':
    unittest.main()
