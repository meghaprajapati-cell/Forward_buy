# Forward Buy Workbench POC

A local Streamlit application for comparing forward-buy options.

## Run

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Open the local URL printed by Streamlit.

## Files

- `calculations.py`: plain calculation functions.
- `data_defaults.py`: starting settings and practice-model values.
- `app.py`: Streamlit screens.
- `tests/test_calculations.py`: calculation checks and sensitivity checks.

## Validation

```powershell
py -m unittest tests/test_calculations.py -v
```

The supplied package did not include `expected_results.csv`, so tests validate the workbook formulas represented in code and include a sensitivity check for changing trucks.

The supplied CSV is included. One external discrepancy is noted: the CSV reports $230,795 for Full-request stock remaining after 365 days, while the extracted workbook formulas calculate $219,878. The app follows the workbook formulas; the test records this discrepancy.

## Client handoff mapping

See `EXCEL_TO_APP_MAPPING.md` for a screen-by-screen mapping of workbook sheets, formulas, inputs, and app features.
