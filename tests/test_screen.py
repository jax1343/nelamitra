import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest


class ScreenTest(unittest.TestCase):
    def test_story_suggestions_require_review_and_leave_dispute_open(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"NELAMITRA_DATA_DIR": directory}):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20).run()
            app.selectbox(key="language").set_value("English").run()
            next(b for b in app.button if b.label == "Start a case").click().run()
            app.text_area(key="input_story").input("We lost our father Ravi last year. My sister objects.").run()
            next(b for b in app.button if b.label == "Suggest fields").click().run()
            self.assertEqual(app.text_input(key="input_owner").value, "")
            next(b for b in app.button if b.label == "Copy these suggestions into the interview").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.text_input(key="input_owner").value, "Ravi")
            self.assertTrue(any("My sister objects." in item.value for item in app.text))
            self.assertIsNone(app.selectbox(key="input_dispute").value)

    def test_kannada_spoken_sample_requires_draft_correction(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"NELAMITRA_DATA_DIR": directory}):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20).run()
            app.selectbox(key="scenario_kn").set_value("spoken").run()
            next(b for b in app.button if b.label == "ಮಾದರಿ ಕುಟುಂಬ ಬಳಸಿ").click().run()
            self.assertEqual(app.text_input(key="input_owner").value, "ರವಿ")
            self.assertEqual(app.text_input(key="input_rtc").value, app.text_input(key="input_dc").value)
            app.text_input(key="input_enrol").input("citizen-test-phrase")
            app.checkbox(key="input_consent").check().run()
            next(b for b in app.button if b.label == "ಉಳಿಸಿ ಮತ್ತು ಮುಂದುವರಿಸಿ").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any("ಕುಟುಂಬ ತಿಳಿಸಿದ ಕರಡು ಹೆಸರನ್ನು ಪರಿಶೀಲಿಸಿ" in m.value for m in app.markdown))
            self.assertFalse(any((b.key or "").startswith("difference_") for b in app.button))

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
