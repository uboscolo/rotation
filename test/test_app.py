import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit is not installed")
class TestPrintLayout(unittest.TestCase):
    def test_print_layout_contains_both_halves_and_escapes_team_name(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file("../app.py").run()
        app.text_input[0].set_value("B5 <Test>")
        app.multiselect[0].set_value(app.multiselect[0].options)
        app.button[0].click().run()

        self.assertFalse(app.exception)
        self.assertEqual(len(app.dataframe), 2)
        print_view = next(element.value for element in app.markdown if 'class="print-layout"' in element.value)
        self.assertIn("B5 &lt;Test&gt;", print_view)
        self.assertEqual(print_view.count("<table"), 2)
        self.assertIn("Half 1", print_view)
        self.assertIn("Half 2", print_view)
        self.assertIn("P1", print_view)
        self.assertIn("P8", print_view)
        for player in ["Isaac", *app.multiselect[0].options]:
            self.assertIn(f">{player}<", print_view)
