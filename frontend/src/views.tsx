import { useState, type ReactNode } from "react";
import { ArrowDownToLine, ArrowUpRight, Info } from "lucide-react";
import {
  type Dashboard,
  type Population,
  percent,
  number,
  friendly,
} from "./types";

export function Note({ children }: { children: ReactNode }) {
  return (
    <div className="note">
      <Info size={18} />
      <p>{children}</p>
    </div>
  );
}
export function Metrics({
  items,
}: {
  items: { label: string; value: string; detail: string }[];
}) {
  return (
    <div className="metrics">
      {items.map((item) => (
        <div key={item.label}>
          <span>{item.label}</span>
          <strong>{item.value}</strong>
          <small>{item.detail}</small>
        </div>
      ))}
    </div>
  );
}
function Panel({
  title,
  subtitle,
  children,
  className = "",
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      <div className="section-heading">
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {children}
    </section>
  );
}

export function Overview({ data }: { data: Dashboard }) {
  const [contract, setContract] = useState("All contracts"),
    [internet, setInternet] = useState("All services"),
    [group, setGroup] =
      useState<keyof Omit<Population, "Churn" | "MonthlyCharges">>("Contract"),
    [minTenure, setMinTenure] = useState(0);
  const population =
    data.groups ??
    data.population!.map((row) => ({
      ...row,
      count: 1,
      departed: Number(row.Churn === "Yes"),
      charges: row.MonthlyCharges,
    }));
  const total = population.reduce((s, r) => s + r.count, 0);
  const selected = population.filter(
    (row) =>
      (contract === "All contracts" || row.Contract === contract) &&
      (internet === "All services" || row.InternetService === internet) &&
      row.tenure >= minTenure,
  );
  const count = selected.reduce((s, r) => s + r.count, 0);
  const churn = selected.reduce((s, r) => s + r.departed, 0);
  const groups = new Map<string, { customers: number; churned: number }>();
  for (const row of selected) {
    const key = String(row[group]),
      entry = groups.get(key) ?? { customers: 0, churned: 0 };
    entry.customers += row.count;
    entry.churned += row.departed;
    groups.set(key, entry);
  }
  const segments = [...groups]
    .map(([name, value]) => ({
      name,
      ...value,
      rate: value.churned / value.customers,
    }))
    .sort((a, b) => b.rate - a.rate);
  return (
    <>
      <div className="filters">
        <label>
          Contract
          <select
            value={contract}
            onChange={(e) => setContract(e.target.value)}
          >
            {["All contracts", "Month-to-month", "One year", "Two year"].map(
              (x) => (
                <option key={x}>{x}</option>
              ),
            )}
          </select>
        </label>
        <label>
          Internet service
          <select
            value={internet}
            onChange={(e) => setInternet(e.target.value)}
          >
            {["All services", "DSL", "Fiber optic", "No"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label className="range">
          Minimum tenure <span>{minTenure} months</span>
          <input
            type="range"
            min="0"
            max="72"
            value={minTenure}
            onChange={(e) => setMinTenure(Number(e.target.value))}
          />
        </label>
        <button
          className="text-button"
          onClick={() => {
            setContract("All contracts");
            setInternet("All services");
            setMinTenure(0);
          }}
        >
          Reset filters
        </button>
      </div>
      {!count ? (
        <div className="empty" role="status">
          <h2>No customers match</h2>
          <p>Reset the filters or lower the minimum tenure.</p>
        </div>
      ) : (
        <>
          <Metrics
            items={[
              {
                label: "Customers",
                value: number(count),
                detail: percent(count / total) + " of all customers",
              },
              {
                label: "Historical churn",
                value: percent(churn / count),
                detail: `${number(churn)} customers left`,
              },
              {
                label: "Average tenure",
                value: `${(selected.reduce((s, r) => s + r.tenure * r.count, 0) / count).toFixed(1)} mo`,
                detail:
                  number(
                    selected.reduce(
                      (s, r) => s + (r.tenure <= 12 ? r.count : 0),
                      0,
                    ),
                  ) + " at 12 months or less",
              },
              {
                label: "Monthly charges",
                value: `$${(selected.reduce((s, r) => s + r.charges, 0) / count).toFixed(2)}`,
                detail: "Average per customer",
              },
            ]}
          />
          <div className="two-column">
            <Panel
              title="Churn by segment"
              subtitle="Share of customers who left each group"
            >
              <label className="compact-select">
                Group by
                <select
                  value={group}
                  onChange={(e) =>
                    setGroup(
                      e.target.value as keyof Omit<
                        Population,
                        "Churn" | "MonthlyCharges"
                      >,
                    )
                  }
                >
                  {[
                    "Contract",
                    "tenure_bucket",
                    "PaymentMethod",
                    "InternetService",
                  ].map((x) => (
                    <option key={x} value={x}>
                      {friendly(x)}
                    </option>
                  ))}
                </select>
              </label>
              <div className="bars">
                {segments.map((segment) => (
                  <div className="bar-row" key={segment.name}>
                    <div>
                      <span>{segment.name}</span>
                      <strong>{percent(segment.rate)}</strong>
                    </div>
                    <div className="track">
                      <div style={{ width: percent(segment.rate, 3) }} />
                    </div>
                    <small>
                      {number(segment.customers)} customers ·{" "}
                      {number(segment.churned)} churned
                    </small>
                  </div>
                ))}
              </div>
            </Panel>
            <Panel
              title="Churned vs. stayed"
              subtitle="Customers matching the filters"
            >
              <div
                className="donut"
                role="img"
                aria-label={`${percent(churn / count)} churned, ${percent(1 - churn / count)} stayed`}
                style={{
                  background: `conic-gradient(var(--orange) ${(churn / count) * 360}deg,var(--teal) 0deg)`,
                }}
              >
                <div>
                  <strong>{percent(churn / count)}</strong>
                  <span>churned</span>
                </div>
              </div>
              <div className="legend">
                <span>
                  <i /> Churned <b>{number(churn)}</b>
                </span>
                <span>
                  <i /> Stayed <b>{number(count - churn)}</b>
                </span>
              </div>
            </Panel>
          </div>
          <Panel title="Segment totals" className="segment-table">
            <div
              className="table-wrap"
              tabIndex={0}
              aria-label="Scrollable segment details"
            >
              <table>
                <thead>
                  <tr>
                    <th>Segment</th>
                    <th>Customers</th>
                    <th>Churned</th>
                    <th>Churn rate</th>
                    <th>Share of departures</th>
                  </tr>
                </thead>
                <tbody>
                  {segments.map((s) => (
                    <tr key={s.name}>
                      <td>{s.name}</td>
                      <td>{number(s.customers)}</td>
                      <td>{number(s.churned)}</td>
                      <td>{percent(s.rate)}</td>
                      <td>{churn ? percent(s.churned / churn) : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      )}
    </>
  );
}

export function Performance({ data }: { data: Dashboard }) {
  const result = data.comparison.find(
    (r) =>
      r.model === data.settings.selected_model &&
      r.policy === "Validation cost",
  )!;
  return (
    <>
      <Metrics
        items={[
          {
            label: "ROC-AUC",
            value: result.roc_auc.toFixed(3),
            detail: "Ranking across all thresholds",
          },
          {
            label: "Recall",
            value: percent(result.recall),
            detail: `${result.tp} of ${result.tp + result.fn} churners found`,
          },
          {
            label: "Precision",
            value: percent(result.precision),
            detail: "Churners among flagged customers",
          },
          {
            label: "Brier score",
            value: result.brier_score.toFixed(3),
            detail: "Probability error · lower is better",
          },
        ]}
      />
      <Note>
        {data.settings.test_usage} The family and threshold use validation cost;
        calibration uses validation Brier score.
      </Note>
      <Panel
        title="Model and decision policy comparison"
        subtitle="Retrospective test cohort · 1,409 customers"
      >
        <div
          className="table-wrap"
          tabIndex={0}
          aria-label="Scrollable model comparison"
        >
          <table>
            <thead>
              <tr>
                {[
                  "Model / policy",
                  "Threshold",
                  "ROC-AUC",
                  "Precision",
                  "Recall",
                  "F1",
                  "Brier",
                  "Error cost",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.comparison.map((row) => (
                <tr
                  className={row === result ? "selected-row" : ""}
                  key={row.model + row.policy}
                >
                  <td>
                    <strong>{row.model}</strong>
                    <small>
                      {row.policy}
                      {row === result ? " · Selected" : ""}
                    </small>
                  </td>
                  <td>{percent(row.threshold, 0)}</td>
                  <td>{row.roc_auc.toFixed(3)}</td>
                  <td>{percent(row.precision)}</td>
                  <td>{percent(row.recall)}</td>
                  <td>{row.f1.toFixed(3)}</td>
                  <td>{row.brier_score.toFixed(3)}</td>
                  <td>{row.cost}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <div className="two-column">
        <Panel
          title="Prediction errors"
          subtitle={`Confusion matrix at the ${percent(result.threshold, 0)} review threshold`}
        >
          <div className="matrix">
            <div>
              <span>Correctly predicted stayed</span>
              <strong>{result.tn}</strong>
              <small>True negatives</small>
            </div>
            <div className="mistake">
              <span>Stayed, but flagged</span>
              <strong>{result.fp}</strong>
              <small>False positives</small>
            </div>
            <div className="mistake">
              <span>Churned, but missed</span>
              <strong>{result.fn}</strong>
              <small>False negatives</small>
            </div>
            <div>
              <span>Correctly flagged churners</span>
              <strong>{result.tp}</strong>
              <small>True positives</small>
            </div>
          </div>
        </Panel>
        <Panel title="Cost of prediction errors">
          <p>
            Missing a churner is assumed to cost five times as much as an
            unnecessary review.
          </p>
          <div className="formula">
            5 × {result.fn} + {result.fp} = <strong>{result.cost}</strong>
          </div>
          <p>
            The lower threshold catches more churners, with more false alarms.
            These are relative cost units, not measured revenue.
          </p>
          <p>
            Calibration improves probability reliability. It does not prove this
            model outperforms XGBoost on future customers.
          </p>
        </Panel>
      </div>
    </>
  );
}

export function Drivers({ data }: { data: Dashboard }) {
  const [index, setIndex] = useState(0),
    customer = data.explanations.cases[index];
  const importance = data.importance.slice(0, 10),
    maximum = importance[0].mean_absolute_shap;
  return (
    <>
      <Note>
        SHAP explains predictions, not causes. Contributions below use the final
        calibrated model and are measured in log-odds.
      </Note>
      <div className="two-column">
        <Panel
          title="Most influential attributes"
          subtitle="Mean absolute SHAP contribution · test customers"
        >
          <div className="bars driver-bars">
            {importance.map((x) => (
              <div className="bar-row" key={x.feature}>
                <div>
                  <span>{friendly(x.feature)}</span>
                  <strong>{x.mean_absolute_shap.toFixed(3)}</strong>
                </div>
                <div className="track">
                  <div
                    style={{ width: percent(x.mean_absolute_shap / maximum) }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Panel>
        <Panel title="What this means for retention">
          <h3>Tenure</h3>
          <p>
            Shorter tenure generally raises model scores. Review onboarding and
            early service experiences.
          </p>
          <h3>Contract and internet service</h3>
          <p>
            Month-to-month contracts and fiber-optic service are associated with
            higher scores in this dataset.
          </p>
          <h3>Limits of the analysis</h3>
          <p>
            Related attributes share information. A driver is a reason to
            investigate, not evidence that changing it will reduce churn.
          </p>
          <div className="subtle-callout">
            Use randomized experiments to establish whether a retention offer
            changes outcomes.
          </div>
        </Panel>
      </div>
      <Panel title="Customer breakdown">
        <label className="compact-select">
          Example account
          <select
            value={index}
            onChange={(e) => setIndex(Number(e.target.value))}
          >
            {data.explanations.cases.map((c, i) => (
              <option value={i} key={c.case}>
                {c.case} · {c.customerID}
              </option>
            ))}
          </select>
        </label>
        <div className="case-summary">
          <strong>{customer.customerID}</strong>
          <span>{percent(customer.score, 2)} model score</span>
          <span className="badge">
            {customer.flagged ? "Flagged for review" : "Below threshold"}
          </span>
        </div>
        <img
          className="explanation-image"
          src={`${import.meta.env.MODE === "pages" ? import.meta.env.BASE_URL : "/api/"}figures/07_customer_${customer.customerID}.png`}
          alt={`SHAP contributions for ${customer.customerID}`}
        />
        <div className="two-column contributions">
          {[
            ["Raises score", customer.top_increases],
            ["Lowers score", customer.top_decreases],
          ].map(([label, values]) => (
            <div key={String(label)}>
              <h3>{String(label)}</h3>
              {Object.entries(values).map(([key, value]) => (
                <p key={key}>
                  <span>{friendly(key)}</span>
                  <strong>
                    {Number(value) > 0 ? "+" : ""}
                    {Number(value).toFixed(3)}
                  </strong>
                </p>
              ))}
            </div>
          ))}
        </div>
        <details>
          <summary>View the SHAP summary across customers</summary>
          <img
            className="explanation-image"
            src={
              (import.meta.env.MODE === "pages"
                ? import.meta.env.BASE_URL
                : "/api/") + "figures/07_shap_summary.png"
            }
            alt="SHAP summary showing contribution distributions for test customers"
          />
        </details>
      </Panel>
    </>
  );
}

export function Queue({ data }: { data: Dashboard }) {
  const [contract, setContract] = useState("All contracts"),
    [search, setSearch] = useState(""),
    [limit, setLimit] = useState(25);
  const filtered = data.queue.filter(
    (row) =>
      (contract === "All contracts" || row.Contract === contract) &&
      row.customerID.toLowerCase().includes(search.trim().toLowerCase()),
  );
  const displayed = filtered.slice(0, limit);
  function download() {
    const columns = [
      "customerID",
      "score",
      "Contract",
      "tenure",
      "InternetService",
      "MonthlyCharges",
    ] as const;
    const csv = [
      columns.join(","),
      ...displayed.map((row) =>
        columns
          .map((key) => `"${String(row[key]).replaceAll('"', '""')}"`)
          .join(","),
      ),
    ].join("\r\n");
    const url = URL.createObjectURL(
      new Blob([csv], { type: "text/csv;charset=utf-8;" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "historical_customer_review.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <>
      <Metrics
        items={[
          {
            label: "Review candidates",
            value: number(data.queue.length),
            detail: "Before search and contract filters",
          },
          {
            label: "Review threshold",
            value: percent(data.settings.selected_threshold, 0),
            detail: "Selected using validation costs",
          },
          {
            label: "Test customers",
            value: number(data.settings.test_customers),
            detail: "Historical demonstration cohort",
          },
          {
            label: "Highest flagged score",
            value: data.queue.length ? percent(data.queue[0].score) : "—",
            detail: "Estimated churn probability",
          },
        ]}
      />
      <Note>
        This is a historical demonstration list. A live retention workflow needs
        eligible active customers and information recorded before outreach.
      </Note>
      <Panel
        title="Customer review list"
        subtitle={`${number(filtered.length)} matches · ${displayed.length} displayed`}
      >
        <div className="filters queue-filters">
          <label>
            Search customer
            <input
              type="search"
              placeholder={
                import.meta.env.MODE === "pages"
                  ? "e.g. DEMO-0001"
                  : "e.g. 5567"
              }
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
          <label>
            Contract
            <select
              value={contract}
              onChange={(e) => setContract(e.target.value)}
            >
              {["All contracts", "Month-to-month", "One year", "Two year"].map(
                (x) => (
                  <option key={x}>{x}</option>
                ),
              )}
            </select>
          </label>
          <label>
            Rows
            <select
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
            >
              {[25, 50, 100, 1409].map((x) => (
                <option key={x} value={x}>
                  {x === 1409 ? "All" : x}
                </option>
              ))}
            </select>
          </label>
          <button
            className="secondary"
            disabled={!displayed.length}
            onClick={download}
          >
            <ArrowDownToLine size={17} /> Export displayed CSV
          </button>
        </div>
        {!displayed.length ? (
          <div className="empty" role="status">
            <h3>No matching customers</h3>
            <p>Try a different customer ID or contract.</p>
          </div>
        ) : (
          <div
            className="table-wrap"
            tabIndex={0}
            aria-label="Scrollable customer review queue"
          >
            <table>
              <thead>
                <tr>
                  {[
                    "Customer",
                    "Model score",
                    "Contract",
                    "Tenure",
                    "Internet service",
                    "Monthly charges",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {displayed.map((row) => (
                  <tr key={row.customerID}>
                    <td className="customer-id">{row.customerID}</td>
                    <td>
                      <span className="score-label">{percent(row.score)}</span>
                      <span className="score-bar">
                        <span style={{ width: percent(row.score) }} />
                      </span>
                    </td>
                    <td>{row.Contract}</td>
                    <td>{row.tenure} mo</td>
                    <td>{row.InternetService}</td>
                    <td>${row.MonthlyCharges.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </>
  );
}

export function Experiment({ data }: { data: Dashboard }) {
  const exp = data.experiment;
  return (
    <>
      <div className="simulation-banner">
        <FlaskLabel />
        <p>
          Outcomes are simulated, not observed treatment results. This
          experiment demonstrates analysis; it does not establish retention
          impact.
        </p>
      </div>
      <Metrics
        items={[
          {
            label: "Simulated difference",
            value: `${(exp.difference_treatment_minus_control * 100).toFixed(1)} pp`,
            detail: "Treatment minus control churn",
          },
          {
            label: "Two-sided p-value",
            value: exp.p_value.toPrecision(3),
            detail: "Pooled two-proportion z-test",
          },
          {
            label: "Required sample",
            value: number(exp.required_total),
            detail: `${exp.required_per_arm} per arm for 80% power`,
          },
          {
            label: "Power at current size",
            value: percent(exp.power_at_available_sample),
            detail: "Under the assumed 8 pp effect",
          },
        ]}
      />
      <div className="two-column">
        <Panel
          title="Simulated outcomes"
          subtitle="Randomized historical high-risk accounts"
        >
          <div className="bars">
            {data.arms.map((arm) => (
              <div className="bar-row" key={arm.arm}>
                <div>
                  <span>{arm.arm}</span>
                  <strong>{percent(arm.churn_rate)}</strong>
                </div>
                <div className="track">
                  <div style={{ width: percent(arm.churn_rate) }} />
                </div>
                <small>
                  {arm.churned} churned / {arm.customers} simulated customers
                </small>
              </div>
            ))}
          </div>
          <p>
            95% Newcombe interval for the difference:{" "}
            <strong>
              {(exp.difference_ci_lower * 100).toFixed(2)} to{" "}
              {(exp.difference_ci_upper * 100).toFixed(2)} percentage points.
            </strong>
          </p>
        </Panel>
        <Panel title="Simulation assumptions">
          <dl className="assumptions">
            <div>
              <dt>Assumed control churn</dt>
              <dd>{percent(exp.assumed_control_churn, 0)}</dd>
            </div>
            <div>
              <dt>Assumed treatment churn</dt>
              <dd>{percent(exp.assumed_treatment_churn, 0)}</dd>
            </div>
            <div>
              <dt>Assumed relative reduction</dt>
              <dd>{percent(exp.assumed_relative_reduction, 0)}</dd>
            </div>
            <div>
              <dt>Assumed follow-up</dt>
              <dd>{exp.assumed_horizon_days} days</dd>
            </div>
          </dl>
          <p>
            Independent Bernoulli outcomes, constant risk within each arm,
            complete follow-up, no spillovers, and a fixed analysis time.
            Historical churn labels are unused.
          </p>
        </Panel>
      </div>
      <Note>
        The model has no validated prediction horizon. The 90-day horizon
        belongs only to this simulated experiment. A real trial must define
        eligibility, costs, outcomes, and its analysis plan before
        randomization.
      </Note>
    </>
  );
}
function FlaskLabel() {
  return (
    <strong>
      <ArrowUpRight size={18} /> Simulated experiment
    </strong>
  );
}
