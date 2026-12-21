"""Interaction tests run against Streamlit's actual app runtime."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP=str(Path(__file__).resolve().parents[1]/'app.py')


class AppTests(unittest.TestCase):
    def setUp(self):
        self.at=AppTest.from_file(APP,default_timeout=60).run()

    def button(self,label):
        return next(b for b in self.at.button if b.label==label)

    def test_default_run_and_stale_warning(self):
        self.assertFalse(self.at.exception)
        self.button('Run simulation').click().run()
        self.assertFalse(self.at.exception)
        self.assertEqual(len(self.at.metric),4)
        self.at.number_input(key='computers').set_value(25).run()
        self.assertTrue(any('Inputs have changed' in x.value for x in self.at.warning))
        self.button('Run simulation').click().run()
        self.assertFalse(self.at.exception)
        self.assertFalse(any('Inputs have changed' in x.value for x in self.at.warning))

    def test_manual_failure_preserves_previous_result(self):
        self.button('Run simulation').click().run()
        old=self.at.session_state['last_run']
        self.at.radio[0].set_value('Manual').run()
        next(t for t in self.at.text_area if t.label=='Session digits').set_value('0').run()
        self.button('Run simulation').click().run()
        self.assertTrue(any('exhausted' in x.value for x in self.at.error))
        self.assertEqual(self.at.session_state['last_run'],old)

    def test_manual_run_and_scenario_comparison(self):
        self.at.radio[0].set_value('Manual').run()
        self.button('Run simulation').click().run()
        self.assertFalse(self.at.exception)
        self.assertEqual(len(self.at.session_state['last_run']['students']),5)
        next(n for n in self.at.number_input if n.label=='Replications per scenario').set_value(2).run()
        self.button('Run comparison').click().run()
        self.assertFalse(self.at.exception)
        self.assertEqual(len(self.at.session_state['comparison'][0]),8)


if __name__=='__main__': unittest.main()
