import shutil
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class UploadedDatasetEditingTests(unittest.TestCase):
    def test_dashboard_starts_without_processed_demo_files(self) -> None:
        project_root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary_directory:
            app_path = Path(temporary_directory) / "dashboard" / "app.py"
            app_path.parent.mkdir()
            shutil.copy2(project_root / "dashboard" / "app.py", app_path)

            app = AppTest.from_file(str(app_path)).run(timeout=60)

        self.assertEqual(len(app.exception), 0)
        self.assertIn(
            "Inactive (>90d)",
            [metric.label for metric in app.metric],
        )

    def test_edit_columns_then_analyze_computed_revenue(self) -> None:
        app_path = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=30)
        csv_data = (
            b"Customer ID,Invoice,InvoiceDate,Revenue,Quantity,Unused\n"
            b"1,O1,2024-01-01,10,2,x\n"
            b"1,O2,2024-02-01,20,3,y\n"
            b"2,O3,2024-02-02,30,1,z\n"
        )
        app.file_uploader[0].set_value(
            ("sample.csv", csv_data, "text/csv")
        ).run(timeout=30)

        delete_control = app.multiselect[0]
        self.assertNotIn("Customer ID", delete_control.options)
        self.assertNotIn("Revenue", delete_control.options)
        delete_control.set_value(["Unused"])
        next(
            button for button in app.button
            if button.label == "Delete selected columns"
        ).click().run(timeout=30)
        self.assertNotIn("Unused", app.session_state["edited_uploaded_data"].columns)

        app.text_input[0].set_value("line_total")
        next(
            selectbox for selectbox in app.selectbox
            if selectbox.label == "First numeric column"
        ).select("Quantity")
        next(
            selectbox for selectbox in app.selectbox
            if selectbox.label == "Operation (+, -, *, /)"
        ).select("*")
        next(
            selectbox for selectbox in app.selectbox
            if selectbox.label == "Second numeric column"
        ).select("Revenue")
        next(
            button for button in app.button
            if button.label == "Add computed column"
        ).click().run(timeout=30)
        self.assertIn("line_total", app.session_state["edited_uploaded_data"].columns)

        next(
            selectbox for selectbox in app.selectbox
            if selectbox.label == "Revenue/Amount (optional)"
        ).select("line_total")
        next(
            button for button in app.button
            if button.label == "Analyze edited dataset"
        ).click().run(timeout=30)

        self.assertEqual(len(app.exception), 0)
        analyzed_sales = app.session_state["uploaded_analysis"]["sales"]
        self.assertEqual(float(analyzed_sales["line_revenue"].sum()), 110.0)


if __name__ == "__main__":
    unittest.main()
