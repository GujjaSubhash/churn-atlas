import { useState, type FormEvent } from "react";
import { ArrowRight, ScanLine } from "lucide-react";
import { Note } from "./views";
import { percent, friendly } from "./types";

const addons = [
  "OnlineSecurity",
  "OnlineBackup",
  "DeviceProtection",
  "TechSupport",
  "StreamingTV",
  "StreamingMovies",
];
const labels: Record<string, string> = {
  OnlineSecurity: "Online security",
  OnlineBackup: "Online backup",
  DeviceProtection: "Device protection",
  TechSupport: "Tech support",
  StreamingTV: "Streaming TV",
  StreamingMovies: "Streaming movies",
};
type Prediction = {
  score: number;
  threshold: number;
  flagged: boolean;
  features: Record<string, string | number | null>;
};

export function ScoreForm({ threshold }: { threshold: number }) {
  const [phone, setPhone] = useState(true),
    [internet, setInternet] = useState("Fiber optic"),
    [unknown, setUnknown] = useState(false);
  const [result, setResult] = useState<Prediction | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const yesNo = (name: string) => (values.has(name) ? "Yes" : "No");
    const payload = {
      gender: String(values.get("gender")),
      SeniorCitizen: values.has("SeniorCitizen") ? 1 : 0,
      Partner: yesNo("Partner"),
      Dependents: yesNo("Dependents"),
      tenure: Number(values.get("tenure")),
      Contract: String(values.get("Contract")),
      MonthlyCharges: Number(values.get("MonthlyCharges")),
      TotalCharges: unknown ? null : Number(values.get("TotalCharges")),
      PaymentMethod: String(values.get("PaymentMethod")),
      PaperlessBilling: yesNo("PaperlessBilling"),
      PhoneService: phone ? "Yes" : "No",
      MultipleLines: phone ? yesNo("MultipleLines") : "No phone service",
      InternetService: internet,
      ...Object.fromEntries(
        addons.map((name) => [
          name,
          internet === "No" ? "No internet service" : yesNo(name),
        ]),
      ),
    };
    setBusy(true);
    setError("");
    setResult(null);
    try {
      if (import.meta.env.MODE === "pages") {
        const [{ predict }, response] = await Promise.all([
          import("./browserModel"),
          fetch(import.meta.env.BASE_URL + "model.json", {
            signal: AbortSignal.timeout(30000),
          }),
        ]);
        if (!response.ok)
          throw new Error("Could not load the model. Please retry.");
        const prediction = predict(payload, await response.json());
        if (prediction.threshold !== threshold)
          throw new Error("The model changed. Refresh the dashboard.");
        setResult(prediction);
        return;
      }
      const response = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(30000),
      });
      if (!response.ok)
        throw new Error(
          response.status === 422
            ? "Some account details are invalid. Check the form and try again."
            : response.status === 503
              ? "The model is unavailable. Rebuild analysis outputs and restart the server."
              : "Scoring failed. Check the server and retry.",
        );
      setResult(await response.json());
    } catch (error) {
      setError(
        error instanceof Error && error.name === "TimeoutError"
          ? "Scoring timed out. Check the server and try again."
          : error instanceof Error
            ? error.message
            : "Unable to calculate this score. Please retry.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Note>
        The model uses historical accounts. It cannot predict when a customer
        will leave.{" "}
        {import.meta.env.MODE === "pages" &&
          "Scoring runs in your browser. Account details stay on this device."}
      </Note>
      <form
        onSubmit={submit}
        onChange={() => {
          setResult(null);
          setError("");
        }}
      >
        <fieldset className="form-fields" disabled={busy}>
          <legend className="sr-only">Customer account details</legend>
          <div className="form-grid">
            <section>
              <h2>Account</h2>
              <p>Relationship and contract details</p>
              <label>
                Gender
                <select name="gender">
                  <option>Female</option>
                  <option>Male</option>
                </select>
              </label>
              <label>
                Tenure in months
                <input
                  required
                  name="tenure"
                  type="number"
                  min="0"
                  max="72"
                  step="1"
                  defaultValue="3"
                />
              </label>
              <label>
                Contract
                <select name="Contract">
                  {["Month-to-month", "One year", "Two year"].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
              <label className="check">
                <input type="checkbox" name="SeniorCitizen" /> Senior citizen
              </label>
              <label className="check">
                <input type="checkbox" name="Partner" /> Has a partner
              </label>
              <label className="check">
                <input type="checkbox" name="Dependents" /> Has dependents
              </label>
            </section>
            <section>
              <h2>Billing</h2>
              <p>Charges and payment preferences</p>
              <label>
                Monthly charges ($)
                <input
                  required
                  name="MonthlyCharges"
                  type="number"
                  min="0"
                  max="10000"
                  step="0.01"
                  defaultValue="94.60"
                />
              </label>
              <label>
                Total charges ($)
                <input
                  required={!unknown}
                  disabled={unknown}
                  name="TotalCharges"
                  type="number"
                  min="0"
                  max="1000000"
                  step="0.01"
                  defaultValue="279.55"
                />
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={unknown}
                  onChange={(e) => setUnknown(e.target.checked)}
                />{" "}
                Total charges are unknown
              </label>
              <label>
                Payment method
                <select name="PaymentMethod">
                  {[
                    "Electronic check",
                    "Mailed check",
                    "Bank transfer (automatic)",
                    "Credit card (automatic)",
                  ].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
              <label className="check">
                <input type="checkbox" name="PaperlessBilling" defaultChecked />{" "}
                Paperless billing
              </label>
            </section>
            <section>
              <h2>Services</h2>
              <p>Products on the account</p>
              <label className="check">
                <input
                  type="checkbox"
                  checked={phone}
                  onChange={(e) => setPhone(e.target.checked)}
                />{" "}
                Phone service
              </label>
              <label className="check">
                <input type="checkbox" name="MultipleLines" disabled={!phone} />{" "}
                Multiple lines
              </label>
              <label>
                Internet service
                <select
                  value={internet}
                  onChange={(e) => setInternet(e.target.value)}
                >
                  {["Fiber optic", "DSL", "No"].map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
              {addons.map((name) => (
                <label className="check" key={name}>
                  <input
                    type="checkbox"
                    name={name}
                    disabled={internet === "No"}
                  />
                  {labels[name]}
                </label>
              ))}
            </section>
          </div>
          <div className="form-actions">
            <p>Unavailable services are excluded automatically.</p>
            <button className="primary" type="submit" disabled={busy}>
              {busy ? "Calculating…" : "Calculate churn score"}
              <ArrowRight size={17} />
            </button>
          </div>
        </fieldset>
      </form>
      <div aria-live="polite" aria-atomic="true">
        {error && (
          <div className="error" role="alert">
            {error}
          </div>
        )}
        {result ? (
          <section className="prediction">
            <div>
              <ScanLine size={26} />
              <h2>
                {result.flagged
                  ? "Flagged for review"
                  : "Below the review threshold"}
              </h2>
              <p>
                Calibrated model score · {percent(result.threshold, 0)} review
                threshold
              </p>
            </div>
            <strong className="prediction-score">
              {result.score < result.threshold &&
              percent(result.score, 4) === percent(result.threshold, 4)
                ? "< " + percent(result.threshold, 0)
                : percent(
                    result.score,
                    Math.abs(result.score - result.threshold) < 0.0005 ? 4 : 1,
                  )}
            </strong>
            <details>
              <summary>Inspect derived SQL features</summary>
              <dl className="assumptions">
                {Object.entries(result.features).map(([name, value]) => (
                  <div key={name}>
                    <dt>{friendly(name)}</dt>
                    <dd>
                      {value === null
                        ? "Missing"
                        : typeof value === "number"
                          ? Number(value.toFixed(3))
                          : value}
                    </dd>
                  </div>
                ))}
              </dl>
            </details>
          </section>
        ) : (
          !busy &&
          !error && (
            <div className="score-placeholder">
              <ScanLine size={22} />
              <span>
                Your result will appear here. The review threshold is{" "}
                {percent(threshold, 0)}.
              </span>
            </div>
          )
        )}
      </div>
    </>
  );
}
