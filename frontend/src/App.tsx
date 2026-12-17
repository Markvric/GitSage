import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import type { FormEvent, ReactNode } from "react";

import {
  Activity,
  ArrowDownToLine,
  ArrowUpRight,
  Bot,
  CheckCircle2,
  CircleAlert,
  Command,
  ExternalLink,
  Github,
  GitBranch,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  X,
  Database,
} from "lucide-react";

import {
  checkHealth,
  fetchIssues,
  syncRepository,
} from "./api";

import type { Issue, SyncResult } from "./types";

type Category = "all" | "bug" | "feature" | "question" | "other";
type View = "overview" | "repositories" | "triage";

function confidence(value?: number | null) {
  if (value == null || Number.isNaN(value)) return "—";
  return `${(value * 100).toFixed(1)}%`;
}

function categoryOf(issue: Issue) {
  return (issue.predicted_category || "unclassified").toLowerCase();
}

function App() {
  const [activeView, setActiveView] = useState<View>("overview");

  const [issues, setIssues] = useState<Issue[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [backendOnline, setBackendOnline] = useState(false);

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState<Category>("all");
  const [stateFilter, setStateFilter] = useState("all");

  const [selected, setSelected] = useState<Issue | null>(null);

  const [owner, setOwner] = useState("fastapi");
  const [repo, setRepo] = useState("fastapi");

  const [syncState, setSyncState] = useState("open");
  const [maxPages, setMaxPages] = useState(1);

  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState("");
  const [syncError, setSyncError] = useState("");

  const [lastSync, setLastSync] = useState<SyncResult | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const loadIssues = useCallback(async (showSpinner = true) => {
    if (showSpinner) setLoading(true);

    setRefreshing(true);

    try {
      const [page, online] = await Promise.all([
        fetchIssues(0, 100),
        checkHealth(),
      ]);

      setIssues(page.items);
      setTotal(page.total);
      setBackendOnline(online);
    } catch (error) {
      setSyncError(
        error instanceof Error
          ? error.message
          : "Unable to load issues."
      );

      setBackendOnline(false);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadIssues();
  }, [loadIssues]);

  const counts = useMemo(() => ({
    bug: issues.filter((i) => categoryOf(i) === "bug").length,
    feature: issues.filter((i) => categoryOf(i) === "feature").length,
    question: issues.filter((i) => categoryOf(i) === "question").length,
    open: issues.filter(
      (i) => (i.state || "").toLowerCase() === "open"
    ).length,
    closed: issues.filter(
      (i) => (i.state || "").toLowerCase() === "closed"
    ).length,
    classified: issues.filter(
      (i) => !!i.predicted_category
    ).length,
  }), [issues]);

  const repositories = useMemo(() => {
    const grouped = new Map<string, Issue[]>();

    for (const issue of issues) {
      const name = issue.repository || "Unknown repository";

      if (!grouped.has(name)) {
        grouped.set(name, []);
      }

      grouped.get(name)!.push(issue);
    }

    return Array.from(grouped.entries()).map(([name, repoIssues]) => ({
      name,
      issues: repoIssues.length,
      open: repoIssues.filter(
        (i) => (i.state || "").toLowerCase() === "open"
      ).length,
      classified: repoIssues.filter(
        (i) => !!i.predicted_category
      ).length,
    }));
  }, [issues]);

  const filteredIssues = useMemo(() => {
    return issues.filter((issue) => {
      const text = `
        ${issue.title}
        ${issue.repository || ""}
        ${issue.issue_number || ""}
      `.toLowerCase();

      const matchesSearch = text.includes(search.toLowerCase());
      const currentCategory = categoryOf(issue);

      const matchesCategory =
        category === "all" ||
        (category === "other"
          ? !["bug", "feature", "question"].includes(currentCategory)
          : currentCategory === category);

      const matchesState =
        stateFilter === "all" ||
        (issue.state || "").toLowerCase() === stateFilter;

      return matchesSearch && matchesCategory && matchesState;
    });
  }, [issues, search, category, stateFilter]);

  async function handleSync(event: FormEvent) {
    event.preventDefault();

    if (!owner.trim() || !repo.trim()) {
      setSyncError("Enter both a GitHub owner and repository name.");
      return;
    }

    setSyncing(true);
    setSyncError("");
    setSyncMessage("");

    try {
      const result = await syncRepository(
        owner.trim(),
        repo.trim(),
        syncState,
        maxPages
      );

      setLastSync(result);

      setSyncMessage(
        `Sync complete · ${result.issues_processed} issues processed · ${result.predicted} predictions generated`
      );

      await loadIssues(false);
    } catch (error) {
      setSyncError(
        error instanceof Error
          ? error.message
          : "Repository synchronization failed."
      );
    } finally {
      setSyncing(false);
    }
  }

  function selectRepository(name: string) {
    const parts = name.split("/");

    if (parts.length === 2) {
      setOwner(parts[0]);
      setRepo(parts[1]);
    }

    setActiveView("repositories");
  }

  const pageInfo = {
    overview: {
      title: "Issue intelligence",
      description:
        "Understand, classify, and organize repository issues with machine learning.",
      breadcrumb: "Overview",
    },
    repositories: {
      title: "Repositories",
      description:
        "Connect GitHub repositories and synchronize their issue data.",
      breadcrumb: "Repositories",
    },
    triage: {
      title: "AI triage",
      description:
        "Explore machine-learning classifications and inspect individual issue predictions.",
      breadcrumb: "AI Triage",
    },
  }[activeView];

  return (
    <div className="app-shell">

      {/* SIDEBAR */}

      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <GitBranch size={21} />
          </div>

          <div>
            <strong>GitSage</strong>
            <span>ISSUE INTELLIGENCE</span>
          </div>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <button
          className={`nav-item ${activeView === "overview" ? "active" : ""}`}
          onClick={() => setActiveView("overview")}
          aria-current={activeView === "overview" ? "page" : undefined}
        >
          <Activity size={17} />
          Overview
          {activeView === "overview" && <span className="nav-dot" />}
        </button>

        <button
          className={`nav-item ${activeView === "repositories" ? "active" : ""}`}
          onClick={() => setActiveView("repositories")}
          aria-current={activeView === "repositories" ? "page" : undefined}
        >
          <Github size={17} />
          Repositories
          {activeView === "repositories" && <span className="nav-dot" />}
        </button>

        <button
          className={`nav-item ${activeView === "triage" ? "active" : ""}`}
          onClick={() => setActiveView("triage")}
          aria-current={activeView === "triage" ? "page" : undefined}
        >
          <Bot size={17} />
          AI triage
          {activeView === "triage" && <span className="nav-dot" />}
        </button>

        <div className="sidebar-bottom">
          <div className="connection-card">
            <span
              className={`status-light ${
                backendOnline ? "online" : "offline"
              }`}
            />

            <div>
              <strong>Backend API</strong>
              <small>
                {backendOnline ? "Connected" : "Not connected"}
              </small>
            </div>
          </div>

          <div className="version">
            GITSAGE <span>v1.0 · MVP</span>
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}

      <main className="main-content">

        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="slash">/</span>
            <strong>{pageInfo.breadcrumb}</strong>
          </div>

          <div className="topbar-right">
            <div className="live-pill">
              <span
                className={`status-light ${
                  backendOnline ? "online" : "offline"
                }`}
              />
              {backendOnline ? "SYSTEM ONLINE" : "API OFFLINE"}
            </div>

            <div className="avatar">GS</div>
          </div>
        </header>

        <section className="page-heading">
          <div>
            <div className="eyebrow">
              <Sparkles size={13} />
              DEVELOPER AI / ISSUE TRIAGE
            </div>

            <h1>
              {pageInfo.title}<span>.</span>
            </h1>

            <p>{pageInfo.description}</p>
          </div>

          <button
            className="button button-secondary"
            onClick={() => void loadIssues()}
            disabled={refreshing}
          >
            <RefreshCw
              size={15}
              className={refreshing ? "spin" : ""}
            />
            Refresh data
          </button>
        </section>

        {/* OVERVIEW */}

        {activeView === "overview" && (
          <>
            <section className="metrics-grid">
              <Metric
                label="Tracked issues"
                value={total.toLocaleString()}
                detail={`${issues.length} currently loaded`}
                icon={<Command size={17} />}
              />

              <Metric
                label="Bugs detected"
                value={counts.bug.toString()}
                detail="Model classification"
                tone="red"
                icon={<CircleAlert size={17} />}
              />

              <Metric
                label="Feature requests"
                value={counts.feature.toString()}
                detail="Model classification"
                tone="blue"
                icon={<Sparkles size={17} />}
              />

              <Metric
                label="Questions"
                value={counts.question.toString()}
                detail="Model classification"
                tone="violet"
                icon={<Bot size={17} />}
              />
            </section>

            <section className="content-grid">
              <SyncPanel
                owner={owner}
                repo={repo}
                setOwner={setOwner}
                setRepo={setRepo}
                syncState={syncState}
                setSyncState={setSyncState}
                maxPages={maxPages}
                setMaxPages={setMaxPages}
                syncing={syncing}
                backendOnline={backendOnline}
                syncMessage={syncMessage}
                syncError={syncError}
                lastSync={lastSync}
                onSubmit={handleSync}
              />

              <DistributionPanel
                counts={counts}
                total={issues.length}
              />
            </section>
          </>
        )}

        {/* REPOSITORIES */}

        {activeView === "repositories" && (
          <>
            <section className="panel sync-panel">
              <div className="panel-heading">
                <div>
                  <div className="panel-kicker">GITHUB CONNECTOR</div>
                  <h2>Connect a repository</h2>
                </div>

                <div className="icon-box">
                  <Github size={19} />
                </div>
              </div>

              <p className="panel-description">
                Enter a public GitHub repository to fetch issues
                and run GitSage classification.
              </p>

              <form onSubmit={handleSync} className="sync-form">
                <div className="form-row">
                  <label>
                    OWNER
                    <input
                      value={owner}
                      onChange={(e) => setOwner(e.target.value)}
                      placeholder="e.g. facebook"
                    />
                  </label>

                  <label>
                    REPOSITORY
                    <input
                      value={repo}
                      onChange={(e) => setRepo(e.target.value)}
                      placeholder="e.g. react"
                    />
                  </label>
                </div>

                <div className="form-row options-row">
                  <label>
                    ISSUE STATE
                    <select
                      value={syncState}
                      onChange={(e) => setSyncState(e.target.value)}
                    >
                      <option value="open">Open</option>
                      <option value="closed">Closed</option>
                      <option value="all">All</option>
                    </select>
                  </label>

                  <label>
                    MAX PAGES
                    <select
                      value={maxPages}
                      onChange={(e) => setMaxPages(Number(e.target.value))}
                    >
                      {[1, 2, 3, 5, 10].map((n) => (
                        <option key={n} value={n}>
                          {n} {n === 1 ? "page" : "pages"}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <button
                  className="button button-primary sync-button"
                  type="submit"
                  disabled={syncing || !backendOnline}
                >
                  {syncing ? (
                    <>
                      <RefreshCw size={16} className="spin" />
                      Synchronizing...
                    </>
                  ) : (
                    <>
                      <ArrowDownToLine size={16} />
                      Sync GitHub issues
                    </>
                  )}
                </button>
              </form>

              {!backendOnline && (
                <div className="inline-note warning">
                  Start the FastAPI backend on port 8000 to enable synchronization.
                </div>
              )}

              {syncMessage && (
                <div className="inline-note success">
                  <CheckCircle2 size={15} />
                  {syncMessage}
                </div>
              )}

              {syncError && (
                <div className="inline-note error">
                  <CircleAlert size={15} />
                  {syncError}
                </div>
              )}

              {lastSync && (
                <div className="sync-summary">
                  <div><span>Fetched</span><strong>{lastSync.fetched}</strong></div>
                  <div><span>Created</span><strong>{lastSync.created}</strong></div>
                  <div><span>Updated</span><strong>{lastSync.updated}</strong></div>
                  <div><span>Predicted</span><strong>{lastSync.predicted}</strong></div>
                </div>
              )}
            </section>

            <section className="repositories-section">
              <div className="issues-heading">
                <div>
                  <div className="panel-kicker">CONNECTED DATA</div>
                  <h2>
                    Available repositories
                    <span className="count-badge">{repositories.length}</span>
                  </h2>
                </div>
              </div>

              {repositories.length === 0 ? (
                <div className="panel empty-repositories">
                  <Database size={30} />
                  <h3>No repositories found</h3>
                  <p>
                    Synchronize a GitHub repository to see its
                    issue statistics here.
                  </p>
                </div>
              ) : (
                <div className="repository-grid">
                  {repositories.map((item) => (
                    <div className="panel repository-card" key={item.name}>
                      <div className="repository-card-top">
                        <div className="icon-box">
                          <Github size={19} />
                        </div>

                        <span className="state-tag open">Connected</span>
                      </div>

                      <h3>{item.name}</h3>

                      <div className="repository-stats">
                        <div>
                          <strong>{item.issues}</strong>
                          <span>Issues</span>
                        </div>

                        <div>
                          <strong>{item.open}</strong>
                          <span>Open</span>
                        </div>

                        <div>
                          <strong>{item.classified}</strong>
                          <span>Classified</span>
                        </div>
                      </div>

                      <button
                        className="button button-secondary repository-select"
                        onClick={() => selectRepository(item.name)}
                      >
                        Use repository
                        <ArrowUpRight size={15} />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </>
        )}

        {/* AI TRIAGE */}

        {activeView === "triage" && (
          <>
            <section className="metrics-grid">
              <Metric
                label="Classified"
                value={counts.classified.toString()}
                detail="Issues with predictions"
                icon={<Bot size={17} />}
              />

              <Metric
                label="Bugs"
                value={counts.bug.toString()}
                detail="Predicted bug reports"
                tone="red"
                icon={<CircleAlert size={17} />}
              />

              <Metric
                label="Features"
                value={counts.feature.toString()}
                detail="Predicted feature requests"
                tone="blue"
                icon={<Sparkles size={17} />}
              />

              <Metric
                label="Questions"
                value={counts.question.toString()}
                detail="Predicted questions"
                tone="violet"
                icon={<ShieldCheck size={17} />}
              />
            </section>

            <div className="panel triage-info">
              <div className="icon-box cyan">
                <Bot size={19} />
              </div>

              <div>
                <h3>GitSage classification engine</h3>
                <p>
                  Model: <strong>gitsage-e4-v1</strong>.
                  Predictions are generated using TF-IDF
                  features and logistic regression.
                </p>
              </div>
            </div>
          </>
        )}

        {/* ISSUE EXPLORER */}

        {activeView !== "repositories" && (
          <section className="panel issues-panel">
            <div className="issues-heading">
              <div>
                <div className="panel-kicker">
                  {activeView === "triage" ? "MODEL PREDICTIONS" : "REPOSITORY DATA"}
                </div>

                <h2>
                  {activeView === "triage" ? "AI triage explorer" : "Issue explorer"}
                  <span className="count-badge">{filteredIssues.length}</span>
                </h2>
              </div>

              <div className="table-actions">
                <div className="search-box">
                  <Search size={15} />
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search issues..."
                  />
                </div>

                <select
                  aria-label="Filter category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value as Category)}
                >
                  <option value="all">All categories</option>
                  <option value="bug">Bugs</option>
                  <option value="feature">Features</option>
                  <option value="question">Questions</option>
                  <option value="other">Unclassified</option>
                </select>

                <select
                  aria-label="Filter state"
                  value={stateFilter}
                  onChange={(e) => setStateFilter(e.target.value)}
                >
                  <option value="all">All states</option>
                  <option value="open">Open</option>
                  <option value="closed">Closed</option>
                </select>
              </div>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ISSUE</th>
                    <th>REPOSITORY</th>
                    <th>STATE</th>
                    <th>AI CATEGORY</th>
                    <th>CONFIDENCE</th>
                    <th />
                  </tr>
                </thead>

                <tbody>
                  {loading ? (
                    <tr>
                      <td colSpan={6} className="empty-cell">
                        Loading issues from GitSage...
                      </td>
                    </tr>
                  ) : filteredIssues.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="empty-cell">
                        No issues match these filters.
                        Synchronize a repository or adjust your search.
                      </td>
                    </tr>
                  ) : (
                    filteredIssues.map((issue) => (
                      <tr
                        key={issue.id}
                        onClick={() => setSelected(issue)}
                        className="issue-row"
                      >
                        <td>
                          <div className="issue-title">
                            {issue.title || "Untitled issue"}
                          </div>

                          <div className="issue-number">
                            #{issue.issue_number ?? issue.github_issue_id ?? issue.id}
                          </div>
                        </td>

                        <td className="repo-cell">
                          {issue.repository || "—"}
                        </td>

                        <td>
                          <span
                            className={`state-tag ${(issue.state || "").toLowerCase()}`}
                          >
                            {issue.state || "unknown"}
                          </span>
                        </td>

                        <td>
                          <CategoryTag category={categoryOf(issue)} />
                        </td>

                        <td className="confidence-cell">
                          {confidence(issue.classification_confidence)}
                        </td>

                        <td>
                          <button
                            className="row-open"
                            aria-label="Open issue details"
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelected(issue);
                            }}
                          >
                            <ArrowUpRight size={16} />
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            <div className="table-footer">
              <span>
                Showing {filteredIssues.length} of {total} issues loaded from the API
              </span>

              <span>Click a row to inspect prediction details</span>
            </div>
          </section>
        )}

        <footer className="footer">
          <span>GITSAGE / ML-POWERED ISSUE TRIAGE</span>
          <span>
            Classification model: <strong>gitsage-e4-v1</strong>
          </span>
        </footer>
      </main>

      {/* ISSUE DETAILS DRAWER */}

      {selected && (
        <div
          className="drawer-backdrop"
          onClick={() => setSelected(null)}
        >
          <aside
            className="detail-drawer"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="drawer-top">
              <div>
                <div className="panel-kicker">ISSUE DETAIL</div>
                <h2>
                  Issue #{selected.issue_number ?? selected.id}
                </h2>
              </div>

              <button
                className="icon-button"
                onClick={() => setSelected(null)}
              >
                <X size={18} />
              </button>
            </div>

            <h3>{selected.title}</h3>

            <div className="drawer-meta">
              <span
                className={`state-tag ${(selected.state || "").toLowerCase()}`}
              >
                {selected.state || "unknown"}
              </span>

              <CategoryTag category={categoryOf(selected)} />
            </div>

            <div className="detail-block">
              <label>REPOSITORY</label>
              <p>{selected.repository || "—"}</p>
            </div>

            <div className="detail-block">
              <label>MODEL CONFIDENCE</label>
              <p className="detail-confidence">
                {confidence(selected.classification_confidence)}
              </p>
            </div>

            <div className="detail-block">
              <label>MODEL VERSION</label>
              <p>{selected.prediction_model_version || "Not available"}</p>
            </div>

            <div className="detail-block">
              <label>EXPLANATION</label>
              <p>
                {selected.prediction_explanation ||
                  "No explanation stored for this issue."}
              </p>
            </div>

            <div className="detail-block">
              <label>PRIORITY</label>
              <p>{selected.predicted_priority || "Not available"}</p>
            </div>

            <div className="detail-block">
              <label>DUPLICATE MATCH</label>
              <p>
                {selected.duplicate_of_issue_id
                  ? `Issue #${selected.duplicate_of_issue_id}`
                  : "Not available"}
              </p>
            </div>

            {selected.html_url && (
              <a
                className="button button-secondary external-link"
                href={selected.html_url}
                target="_blank"
                rel="noreferrer"
              >
                Open on GitHub
                <ExternalLink size={15} />
              </a>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}

/* REUSABLE COMPONENTS */

function SyncPanel({
  owner,
  repo,
  setOwner,
  setRepo,
  syncState,
  setSyncState,
  maxPages,
  setMaxPages,
  syncing,
  backendOnline,
  syncMessage,
  syncError,
  lastSync,
  onSubmit,
}: {
  owner: string;
  repo: string;
  setOwner: (value: string) => void;
  setRepo: (value: string) => void;
  syncState: string;
  setSyncState: (value: string) => void;
  maxPages: number;
  setMaxPages: (value: number) => void;
  syncing: boolean;
  backendOnline: boolean;
  syncMessage: string;
  syncError: string;
  lastSync: SyncResult | null;
  onSubmit: (event: FormEvent) => void;
}) {
  return (
    <div className="panel sync-panel">
      <div className="panel-heading">
        <div>
          <div className="panel-kicker">GITHUB CONNECTOR</div>
          <h2>Synchronize repository</h2>
        </div>

        <div className="icon-box">
          <Github size={19} />
        </div>
      </div>

      <p className="panel-description">
        Fetch issues from a public GitHub repository and run GitSage classification.
      </p>

      <form onSubmit={onSubmit} className="sync-form">
        <div className="form-row">
          <label>
            OWNER
            <input
              value={owner}
              onChange={(e) => setOwner(e.target.value)}
              placeholder="e.g. facebook"
            />
          </label>

          <label>
            REPOSITORY
            <input
              value={repo}
              onChange={(e) => setRepo(e.target.value)}
              placeholder="e.g. react"
            />
          </label>
        </div>

        <div className="form-row options-row">
          <label>
            ISSUE STATE
            <select
              value={syncState}
              onChange={(e) => setSyncState(e.target.value)}
            >
              <option value="open">Open</option>
              <option value="closed">Closed</option>
              <option value="all">All</option>
            </select>
          </label>

          <label>
            MAX PAGES
            <select
              value={maxPages}
              onChange={(e) => setMaxPages(Number(e.target.value))}
            >
              {[1, 2, 3, 5, 10].map((n) => (
                <option key={n} value={n}>
                  {n} {n === 1 ? "page" : "pages"}
                </option>
              ))}
            </select>
          </label>
        </div>

        <button
          className="button button-primary sync-button"
          type="submit"
          disabled={syncing || !backendOnline}
        >
          {syncing ? (
            <>
              <RefreshCw size={16} className="spin" />
              Synchronizing...
            </>
          ) : (
            <>
              <ArrowDownToLine size={16} />
              Sync GitHub issues
            </>
          )}
        </button>
      </form>

      {!backendOnline && (
        <div className="inline-note warning">
          Start the FastAPI backend on port 8000 to enable synchronization.
        </div>
      )}

      {syncMessage && (
        <div className="inline-note success">
          <CheckCircle2 size={15} />
          {syncMessage}
        </div>
      )}

      {syncError && (
        <div className="inline-note error">
          <CircleAlert size={15} />
          {syncError}
        </div>
      )}

      {lastSync && (
        <div className="sync-summary">
          <div><span>Fetched</span><strong>{lastSync.fetched}</strong></div>
          <div><span>Created</span><strong>{lastSync.created}</strong></div>
          <div><span>Updated</span><strong>{lastSync.updated}</strong></div>
          <div><span>Predicted</span><strong>{lastSync.predicted}</strong></div>
        </div>
      )}
    </div>
  );
}

function DistributionPanel({
  counts,
  total,
}: {
  counts: {
    bug: number;
    feature: number;
    question: number;
    classified: number;
  };
  total: number;
}) {
  return (
    <div className="panel distribution-panel">
      <div className="panel-heading">
        <div>
          <div className="panel-kicker">MODEL OUTPUT</div>
          <h2>Classification overview</h2>
        </div>

        <div className="icon-box cyan">
          <Bot size={19} />
        </div>
      </div>

      <p className="panel-description">
        Distribution across the currently loaded issues.
      </p>

      <div className="distribution-list">
        <Distribution label="Bug" count={counts.bug} total={total} color="red" />
        <Distribution label="Feature" count={counts.feature} total={total} color="blue" />
        <Distribution label="Question" count={counts.question} total={total} color="violet" />
      </div>

      <div className="distribution-footer">
        <ShieldCheck size={15} />
        {counts.classified} of {total} loaded issues have a model classification.
      </div>

      <div className="small-disclaimer">
        Predictions are model outputs, not verified ground-truth labels.
      </div>
    </div>
  );
}

function Metric({
  label,
  value,
  detail,
  icon,
  tone = "cyan",
}: {
  label: string;
  value: string;
  detail: string;
  icon: ReactNode;
  tone?: string;
}) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${tone}`}>{icon}</div>
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-detail">{detail}</div>
    </div>
  );
}

function Distribution({
  label,
  count,
  total,
  color,
}: {
  label: string;
  count: number;
  total: number;
  color: string;
}) {
  const pct = total ? (count / total) * 100 : 0;

  return (
    <div className="distribution-item">
      <div className="distribution-top">
        <span>{label}</span>
        <strong>
          {count} <small>{pct.toFixed(0)}%</small>
        </strong>
      </div>

      <div className="bar-track">
        <div
          className={`bar-fill ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

function CategoryTag({ category }: { category: string }) {
  const normalized = ["bug", "feature", "question"].includes(category)
    ? category
    : "unclassified";

  return (
    <span className={`category-tag ${normalized}`}>
      <span />
      {normalized}
    </span>
  );
}

export default App;