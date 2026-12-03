import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest


class ScreenTest(unittest.TestCase):
    def test_sample_resume_approve_and_lock(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"NELAMITRA_DATA_DIR": directory}):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20)
            app.run()
            self.assertFalse(app.exception)
            app.selectbox(key="language").set_value("English").run()
            def click(label):
                next(b for b in app.button if b.label == label).click().run()
                self.assertFalse(app.exception)

            click("Try the sample family")
            app.text_input(key="input_enrol").input("citizen-test-phrase")
            app.checkbox(key="input_consent").check().run()
            click("Save and continue")
            code = app.session_state["code"]
            self.assertIn("Review before", app.subheader[0].value)
            click("Lock and clear this screen")
            app.selectbox(key="language").set_value("English").run()
            next(w for w in app.text_input if w.label == "Private code").input(code).run()
            click("Unlock case")
            next(w for w in app.text_input if w.label == "Citizen approval phrase").input("citizen-test-phrase").run()
            click("I approve this sandbox rehearsal")
            self.assertIn("acknowledged", app.subheader[0].value)
