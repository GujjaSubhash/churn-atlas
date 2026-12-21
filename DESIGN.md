# Churn Atlas design

An analyst workspace for reviewing historical churn, comparing model evidence, and scoring an account. The user works at a laptop in ordinary daylight; the light content canvas supports extended reading while the dark sidebar separates navigation.

## Name and mark

Churn Atlas maps customer departures across contract types, service plans and tenure groups. The teal routes form a C and follow the same curve. An orange route branches away to represent a departing customer. These colors match the outcomes chart. The sidebar and browser tab share `frontend/public/churn-atlas.svg`.

## Typography and color

- Manrope variable font, bundled in `frontend/public/Manrope.ttf` under the included SIL Open Font License. No external font requests are required. Segoe UI is the fallback.
- Cream canvas `#EFE8DD`, warm paper surfaces `#FFFCF7`, charcoal navigation and text `#303841`.
- Teal `#76ABAE` represents segment rates and retained customers. Orange `#FF5722` marks departures in the outcome chart and accents the brand and action icons.
- Darker teal and burnt orange preserve legibility for small labels and keyboard focus on light surfaces. Charts include text values and use the same colors as their legends.
- Titles use a fixed scale, weight 750 and modest negative tracking. Measurements use tabular numerals; prose uses normal spacing.

## Layout and behavior

Six persistent navigation choices cover overview, model evidence, drivers, scoring, review queue, and simulated experiment. Each page provides a descriptive title, useful measurements, then the relevant chart, table, or form. Filters precede the overview they affect. Summary measures share one bordered strip rather than separate floating cards.

Below 900px, navigation becomes a three-column grid. Below 650px, navigation uses two columns, form columns stack and the metric strip becomes two columns. Wide tables retain horizontal scrolling inside focusable regions. Inputs keep visible labels, keyboard behavior and contrasting focus rings. A skip link moves past navigation. A small content entrance and hover transitions respect reduced-motion preferences.

## Data integrity

Views read the canonical model and policy. No frontend training or invented performance figures. Retrospective evaluation, historical review lists, and the model's uncertain future applicability remain clearly labeled. SHAP represents model explanations rather than intervention effects.

## Maintenance

React views live in `frontend/src/`, with shared tokens and responsive styles in `style.css`. FastAPI supplies canonical artifacts and validated inference through `src/api.py`. Loading, retry, validation, empty filters, and stale prediction states are explicit. Changing any scoring input clears the old score. CSV export uses exactly the displayed rows.

The optional Streamlit implementation retains its original styles in `app/`. Inspect both implementations after dependency upgrades. Production frontend assets are fingerprinted by Vite; rebuild them after source changes.

The Manrope asset and its license were downloaded from the Google Fonts repository (`ofl/manrope`). Charts and customer explanations derive from this project's saved analysis outputs.
