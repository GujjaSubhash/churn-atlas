# Dashboard review

The redesign preserves the canonical calibrated model, validation-selected threshold,
saved results, and SQL feature preparation. It changes presentation only.

## Functional checks

`python -m app.smoke_test` passed for all five pages, default customer scoring,
unknown total charges, empty overview filters, and an empty customer review list.
The smoke test also reads the actual CSV bytes registered in Streamlit's media
storage and verifies that they match the displayed 25 customer rows, with scores
in descending order and a CSV download URL.

## Browser review

Inspected the overview, model performance, SHAP drivers, scoring form, and customer
queue in the local browser. Submitted the prefilled scoring form and observed a
65.5% calibrated score with a review recommendation. Confirmed the Manrope font
loaded. Reviewed layouts at 1440, 1024, 768, and 390 pixel widths; checked the phone
form, overview, and collapsible navigation. Corrected exposed stylesheet text and
the blank space previously left by the collapsed sidebar. Reset the viewport after
inspection.

## Remaining verification limits

The browser automation timed out while checking the save-to-disk interaction.
The server-side download payload is verified; the browser save dialog was not.
This review is not a full screen-reader audit or a
cross-browser certification. Framework-specific CSS should be reviewed after
Streamlit upgrades.
