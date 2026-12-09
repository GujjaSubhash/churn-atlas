# Retention dashboard design

An analyst workspace for reviewing historical churn, comparing model evidence, and scoring an account. The user works at a laptop in ordinary daylight; the light content canvas supports extended reading while the dark sidebar separates navigation.

## Typography and color

- Manrope variable font, bundled in `app/assets/Manrope.ttf` under the included SIL Open Font License. No external font requests are required. Segoe UI is the fallback.
- Canvas `#F6F8FA`; content surface `#FFFFFF`; navigation `#132F35`.
- Primary text `#182D36`; secondary text `#526670`; action color `#12695C`.
- Chart series `#176C70`, with neutral `#DCE6E8` for the complementary historical outcome. Text labels accompany color.
- Titles use a fixed scale, weight 750 and modest negative tracking. Measurements use tabular numerals; prose uses normal spacing.

## Layout and behavior

Five persistent navigation choices preserve the original analysis workflow. A compact context bar identifies the historical dataset. Each page provides a descriptive title, useful measurements, then the relevant chart, table, or form. Filters precede the overview they affect. Summary measures share one bordered strip rather than separate floating cards.

At narrow widths, native sidebar controls collapse navigation, form columns stack, and the metric strip becomes two columns. Wide tables retain their native horizontal scrolling. Inputs keep visible labels, keyboard behavior and focus rings. Hover transitions are short and disabled for reduced-motion preferences.

## Data integrity

Views read the canonical model and policy. No frontend training or invented performance figures. Retrospective evaluation, historical review lists, and the model's uncertain future applicability remain clearly labeled. SHAP represents model explanations rather than intervention effects.

## Maintenance

Presentation helpers live in `app/ui.py`; scoped styles in `app/assets/dashboard.css`; native theme settings in `.streamlit/config.toml`. Streamlit test IDs and sidebar markup are framework-dependent: inspect the interface after a dependency upgrade. Style caching includes asset modification times so CSS edits become visible on rerun.

The Manrope asset and its license were downloaded from the Google Fonts repository (`ofl/manrope`). Charts and customer explanations derive from this project's saved analysis outputs.
