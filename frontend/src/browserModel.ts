// The static portfolio demo uses the fitted model exported by src.export_demo.
type Account = Record<string, string | number | null>;
type Model = {
  intercept: number;
  threshold: number;
  numeric: Record<
    string,
    { median: number; mean: number; scale: number; coefficient: number }
  >;
  categories: Record<string, Record<string, number>>;
};

export function predict(account: Account, model: Model) {
  const months = Number(account.tenure);
  const average =
    months && account.TotalCharges != null
      ? Number(account.TotalCharges) / months
      : null;
  const features = {
    tenure_bucket:
      months <= 12
        ? "00-12 months"
        : months <= 24
          ? "13-24 months"
          : months <= 48
            ? "25-48 months"
            : "49+ months",
    num_subscribed_services:
      [
        "PhoneService",
        "MultipleLines",
        "OnlineSecurity",
        "OnlineBackup",
        "DeviceProtection",
        "TechSupport",
        "StreamingTV",
        "StreamingMovies",
      ].filter((key) => account[key] === "Yes").length +
      Number(["DSL", "Fiber optic"].includes(String(account.InternetService))),
    avg_monthly_spend: average,
    monthly_to_average_ratio: average
      ? Number(account.MonthlyCharges) / average
      : null,
    has_support_services: Number(
      account.TechSupport === "Yes" || account.OnlineSecurity === "Yes",
    ),
    contract_risk: Number(account.Contract === "Month-to-month"),
  };
  const row: Account = { ...account, ...features };
  let margin = model.intercept;
  for (const [name, term] of Object.entries(model.numeric)) {
    margin +=
      (term.coefficient * (Number(row[name] ?? term.median) - term.mean)) /
      term.scale;
  }
  for (const [name, weights] of Object.entries(model.categories)) {
    margin += weights[String(row[name])] ?? 0;
  }
  const score = 1 / (1 + Math.exp(-margin));
  if (!Number.isFinite(score))
    throw new Error("Check the account values and try again.");
  return {
    score,
    threshold: model.threshold,
    flagged: score >= model.threshold,
    features,
  };
}
