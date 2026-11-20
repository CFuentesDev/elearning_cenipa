import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    'curriculum_validator',
    Path(__file__).parents[1] / 'addons/cenipa_academic_core/services/curriculum_validator.py',
)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
CurriculumNode = validator.CurriculumNode


class CurriculumValidatorTest(unittest.TestCase):
    def test_valid_dag_and_term_ordering(self):
        nodes = [
            CurriculumNode(1, 'Biología I', term_number=1),
            CurriculumNode(2, 'Química General', term_number=1),
            CurriculumNode(3, 'Biología II', term_number=2, prerequisite_ids=(1,), corequisite_ids=(2,)),
        ]
        validator.validate_curriculum_graph(nodes)
        validator.validate_term_ordering(nodes)

    def test_detects_self_loop_and_cycle(self):
        with self.assertRaises(ValueError):
            validator.validate_curriculum_graph([CurriculumNode(1, 'A', 1, prerequisite_ids=(1,))])

        with self.assertRaises(ValueError):
            validator.validate_curriculum_graph([
                CurriculumNode(1, 'A', 1, prerequisite_ids=(2,)),
                CurriculumNode(2, 'B', 2, prerequisite_ids=(1,)),
            ])

    def test_rejects_prerequisite_in_same_or_future_term(self):
        with self.assertRaises(ValueError):
            validator.validate_term_ordering([
                CurriculumNode(1, 'A', term_number=2),
                CurriculumNode(2, 'B', term_number=2, prerequisite_ids=(1,)),
            ])

    def test_eligibility_checks_prereqs_and_coreqs(self):
        eligible, miss_pre, miss_co = validator.check_subject_eligibility(
            prerequisite_ids=[101],
            corequisite_ids=[102],
            approved_subject_ids={101},
            concurrent_subject_ids={102},
        )
        self.assertTrue(eligible)
        self.assertEqual(miss_pre, [])
        self.assertEqual(miss_co, [])

        eligible2, miss_pre2, miss_co2 = validator.check_subject_eligibility(
            prerequisite_ids=[101],
            corequisite_ids=[102],
            approved_subject_ids=set(),
            concurrent_subject_ids={101},
        )
        self.assertFalse(eligible2)
        self.assertEqual(miss_pre2, [101])
        self.assertEqual(miss_co2, [102])


if __name__ == '__main__':
    unittest.main()

