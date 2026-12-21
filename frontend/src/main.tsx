import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  LoaderCircle,
  ArrowUpRight,
  BarChart3,
  ChartNoAxesCombined,
  FlaskConical,
  Layers3,
  RefreshCw,
  ScanLine,
  Users,
} from "lucide-react";
import type { Dashboard } from "./types";
import { percent } from "./types";
import { Overview, Performance, Drivers, Queue, Experiment } from "./views";
import { ScoreForm } from "./score";
import "./style.css";

const pages = [
  {
    name: "Overview",
    title: "Customer churn",
    description: "Historical outcomes from IBM Telco Customer Churn",
    icon: ChartNoAxesCombined,
  },
  {
    name: "Model evidence",
    title: "Model performance",
    description: "Test results for the selected model and its alternatives",
    icon: BarChart3,
  },
  {
    name: "Churn drivers",
    title: "Churn drivers",
    description: "How account details affect the model’s predictions",
    icon: Layers3,
  },
  {
    name: "Score a customer",
    title: "Score a customer",
    description: "Edit the sample account to estimate churn risk.",
    icon: ScanLine,
  },
  {
    name: "Review queue",
    title: "Review queue",
    description: "Historical test accounts, ranked by churn score",
    icon: Users,
  },
  {
    name: "Simulated experiment",
    title: "Retention offer simulation",
    description: "A simulated 90-day comparison of two customer groups",
    icon: FlaskConical,
  },
];

function App() {
  const [page, setPage] = useState(0),
    [data, setData] = useState<Dashboard | null>(null),
    [error, setError] = useState(""),
    [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError("");
    setData(null);
    fetch(
      import.meta.env.MODE === "pages"
        ? import.meta.env.BASE_URL + "dashboard.json"
        : "/api/dashboard",
      {
        signal: AbortSignal.any([
          controller.signal,
          AbortSignal.timeout(30000),
        ]),
      },
    )
      .then(async (response) => {
        if (!response.ok)
          throw new Error(
            response.status === 503
              ? "Analysis outputs are unavailable. Run python -m src.pipeline and restart the server."
              : "The dashboard could not be loaded. Check your connection and retry.",
          );
        return response.json();
      })
      .then(setData)
      .catch((error) => {
        if (error.name !== "AbortError")
          setError(
            error.name === "TimeoutError"
              ? "Loading timed out. Check the API server and retry."
              : error.message,
          );
      });
    return () => controller.abort();
  }, [attempt]);
  useEffect(() => {
    document.title = `${pages[page].name} · Churn Atlas`;
  }, [page]);
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <div className="workspace">
        <aside className="sidebar">
          <a className="brand" href="#" onClick={() => setPage(0)}>
            <img
              src={import.meta.env.BASE_URL + "churn-atlas.svg"}
              alt=""
              width="42"
              height="42"
            />
            <span>Churn Atlas</span>
          </a>
          <p className="brand-sub">Telecom retention analysis</p>
          <nav aria-label="Workspace">
            {pages.map((item, index) => (
              <button
                key={item.name}
                aria-current={page === index ? "page" : undefined}
                onClick={() => setPage(index)}
              >
                <item.icon size={19} />
                <span>{item.name}</span>
                {page === index && <span className="nav-dot" />}
              </button>
            ))}
          </nav>
          <div className="policy">
            <small>Scoring model</small>
            <strong>{data?.settings.selected_model ?? "Loading model…"}</strong>
            <p>
              {data ? percent(data.settings.selected_threshold, 0) : "—"} review
              threshold
            </p>
          </div>
        </aside>
        <div className="canvas">
          <main id="main">
            <header className="page-header">
              <div>
                <h1>{pages[page].title}</h1>
                <p>{pages[page].description}</p>
              </div>
              {page === 0 && (
                <button className="primary" onClick={() => setPage(4)}>
                  Review flagged accounts <ArrowUpRight size={17} />
                </button>
              )}
            </header>
            {error ? (
              <section className="empty" role="alert">
                <h2>Unable to open this workspace</h2>
                <p>{error}</p>
                <button
                  className="primary"
                  onClick={() => setAttempt(attempt + 1)}
                >
                  <RefreshCw size={16} /> Try again
                </button>
              </section>
            ) : !data ? (
              <div className="loading" role="status">
                <LoaderCircle size={24} /> Loading customer data…
              </div>
            ) : (
              <div className="page-content" key={page}>
                {page === 0 ? (
                  <Overview data={data} />
                ) : page === 1 ? (
                  <Performance data={data} />
                ) : page === 2 ? (
                  <Drivers data={data} />
                ) : page === 3 ? (
                  <ScoreForm threshold={data.settings.selected_threshold} />
                ) : page === 4 ? (
                  <Queue data={data} />
                ) : (
                  <Experiment data={data} />
                )}
              </div>
            )}
            <footer>Source · IBM Telco Customer Churn</footer>
          </main>
        </div>
      </div>
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
