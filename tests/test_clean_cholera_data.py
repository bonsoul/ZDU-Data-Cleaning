import unittest

import pandas as pd

from Cleaning_Scripts.clean_cholera_data import clean_dataframe


class CleanCholeraDataTests(unittest.TestCase):
    def test_cleaning_applies_notebook_filters_and_fills(self):
        source = pd.DataFrame(
            {
                "County": ["A", "B", "C", None],
                "Sub County": ["A1", "B1", "C1", "D1"],
                "Ward": [None, "Ward 2", "Ward 3", "Ward 4"],
                "Village/town": [None, "Town 2", "Town 3", "Town 4"],
                "Age": [10, 121, 30, 40],
                "Sex": ["male", "F", "other", "F"],
                "Year": [None, 2020, 2024, 2021],
                "Dates of Onset": ["2019-04-05", "2020-03-01", "2022-01-01", "2021-01-01"],
                "Date seen at Health Facility": [None, None, None, None],
                "Outcome (A/D)": [None, "alive", "D", "A"],
                "source_sheet": ["s1", "s2", "s3", "s4"],
            }
        )

        cleaned = clean_dataframe(source)

        self.assertEqual(len(cleaned), 1)
        row = cleaned.iloc[0]
        self.assertEqual(row["Year"], 2019)
        self.assertEqual(row["Sex"], "M")
        self.assertEqual(row["Outcome (A/D)"], "Unknown")
        self.assertEqual(row["Ward"], "A1")
        self.assertEqual(row["Village/town"], "Unknown")
        self.assertEqual(row["Date seen at Health Facility"], pd.Timestamp("2019-04-05"))
        self.assertNotIn("source_sheet", cleaned.columns)

    def test_missing_required_input_columns_fail_explicitly(self):
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            clean_dataframe(pd.DataFrame({"County": ["A"]}))


if __name__ == "__main__":
    unittest.main()
