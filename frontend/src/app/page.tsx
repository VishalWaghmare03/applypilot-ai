"use client";

import {
  BriefcaseBusiness,
  CheckCircle2,
  FileText,
  KeyRound,
  Loader2,
  LogOut,
  Play,
  RefreshCw,
  Send,
  ShieldCheck,
  Upload,
  UserPlus
} from "lucide-react";
import type { FormEvent, ReactNode } from "react";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  api,
  Application,
  Charts,
  Credential,
  Job,
  login,
  Metrics,
  register,
  Resume,
  User
} from "@/lib/api";

const portals = ["naukri", "linkedin", "indeed", "instahyre", "hirist", "wellfound"];
const statuses = ["applied", "viewed", "shortlisted", "interview", "rejected", "offer"];

type LoadState = "idle" | "loading" | "error";

export default function Home() {
  const [token, setToken] = useState<string | null>(null);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [authMessage, setAuthMessage] = useState("");
  const [state, setState] = useState<LoadState>("idle");
  const [busy, setBusy] = useState("");

  const [user, setUser] = useState<User | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [charts, setCharts] = useState<Charts | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [credentials, setCredentials] = useState<Credential[]>([]);
  const [minScore, setMinScore] = useState(85);
  const applyParamHandled = useRef(false);

  useEffect(() => {
    const stored = localStorage.getItem("p_app_token");
    if (stored) {
      setToken(stored);
    }
  }, []);

  useEffect(() => {
    if (token) {
      refreshAll(token);
    }
  }, [token]);

  async function refreshAll(activeToken = token) {
    if (!activeToken) return;
    setState("loading");
    try {
      const [me, nextMetrics, nextCharts, nextJobs, nextResumes, nextApps, nextCreds] =
        await Promise.all([
          api<User>("/auth/me", { token: activeToken }),
          api<Metrics>("/dashboard/metrics", { token: activeToken }),
          api<Charts>("/dashboard/charts", { token: activeToken }),
          api<Job[]>(`/jobs?min_score=${minScore}&limit=100`, { token: activeToken }),
          api<Resume[]>("/resumes", { token: activeToken }),
          api<Application[]>("/applications", { token: activeToken }),
          api<Credential[]>("/credentials", { token: activeToken })
        ]);
      setUser(me);
      setMetrics(nextMetrics);
      setCharts(nextCharts);
      setJobs(nextJobs);
      setResumes(nextResumes);
      setApplications(nextApps);
      setCredentials(nextCreds);
      setState("idle");
    } catch (error) {
      setState("error");
      setAuthMessage(error instanceof Error ? error.message : "Unable to load app data");
    }
  }

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy("auth");
    setAuthMessage("");
    try {
      if (mode === "register") {
        await register(email, password, fullName);
      }
      const session = await login(email, password);
      localStorage.setItem("p_app_token", session.access_token);
      setToken(session.access_token);
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Authentication failed");
    } finally {
      setBusy("");
    }
  }

  function signOut() {
    localStorage.removeItem("p_app_token");
    setToken(null);
    setUser(null);
  }

  async function discoverJobs() {
    setBusy("discover");
    try {
      await api<{ task_id: string; status: string }>("/jobs/discover", {
        method: "POST",
        token
      });
      await refreshAll();
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Discovery failed");
    } finally {
      setBusy("");
    }
  }

  async function applyToJob(jobId: number) {
    setBusy(`apply-${jobId}`);
    try {
      await api<Application>(`/applications/jobs/${jobId}/apply`, {
        method: "POST",
        token,
        body: JSON.stringify({ resume_id: null, auto_submit: false })
      });
      await refreshAll();
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Application failed");
    } finally {
      setBusy("");
    }
  }

  async function updateApplication(applicationId: number, status: string) {
    setBusy(`status-${applicationId}`);
    try {
      await api<Application>(`/applications/${applicationId}`, {
        method: "PATCH",
        token,
        body: JSON.stringify({ status })
      });
      await refreshAll();
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Status update failed");
    } finally {
      setBusy("");
    }
  }

  const appliedJobIds = useMemo(
    () => new Set(applications.map((application) => application.job_id)),
    [applications]
  );

  useEffect(() => {
    if (!token || applyParamHandled.current) return;
    const applyId = Number(new URLSearchParams(window.location.search).get("apply"));
    if (!applyId || appliedJobIds.has(applyId)) return;
    applyParamHandled.current = true;
    applyToJob(applyId);
  }, [token, appliedJobIds]);

  if (!token) {
    return (
      <main className="auth-screen">
        <section className="auth-panel">
          <div>
            <p className="eyebrow">ApplyPilot AI</p>
            <h1>Job Application Command Center</h1>
            <p className="subtle">
              AI matching, tailored resumes, portal credentials, and application tracking in
              one workspace.
            </p>
          </div>
          <div className="segmented">
            <button className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>
              <ShieldCheck size={16} /> Sign in
            </button>
            <button
              className={mode === "register" ? "active" : ""}
              onClick={() => setMode("register")}
            >
              <UserPlus size={16} /> Register
            </button>
          </div>
          <form onSubmit={submitAuth} className="form-stack">
            {mode === "register" && (
              <label>
                Full name
                <input value={fullName} onChange={(event) => setFullName(event.target.value)} />
              </label>
            )}
            <label>
              Email
              <input
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </label>
            <button className="primary" disabled={busy === "auth"}>
              {busy === "auth" ? <Loader2 className="spin" size={16} /> : <ShieldCheck size={16} />}
              {mode === "login" ? "Sign in" : "Create account"}
            </button>
          </form>
          {authMessage && <p className="alert">{authMessage}</p>}
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">ApplyPilot AI</p>
          <h1>{user?.full_name || user?.email || "Workspace"}</h1>
        </div>
        <div className="toolbar">
          <label className="score-filter">
            Min score
            <input
              type="range"
              min="0"
              max="100"
              value={minScore}
              onChange={(event) => setMinScore(Number(event.target.value))}
              onMouseUp={() => refreshAll()}
              onTouchEnd={() => refreshAll()}
            />
            <strong>{minScore}</strong>
          </label>
          <button onClick={() => refreshAll()} title="Refresh">
            {state === "loading" ? <Loader2 className="spin" size={18} /> : <RefreshCw size={18} />}
          </button>
          <button onClick={signOut} title="Sign out">
            <LogOut size={18} />
          </button>
        </div>
      </header>

      {authMessage && <p className="alert">{authMessage}</p>}

      <section className="metrics-grid">
        <Metric icon={<BriefcaseBusiness />} label="Jobs" value={metrics?.jobs_found ?? 0} />
        <Metric icon={<Send />} label="Applied" value={metrics?.jobs_applied ?? 0} />
        <Metric icon={<CheckCircle2 />} label="Avg match" value={metrics?.average_match_score ?? 0} />
        <Metric icon={<ShieldCheck />} label="Interviews" value={metrics?.interviews ?? 0} />
      </section>

      <section className="workspace-grid">
        <div className="panel wide">
          <div className="panel-head">
            <h2>Matched Jobs</h2>
            <button className="primary" onClick={discoverJobs} disabled={busy === "discover"}>
              {busy === "discover" ? <Loader2 className="spin" size={16} /> : <Play size={16} />}
              Discover
            </button>
          </div>
          <div className="job-list">
            {jobs.map((job) => (
              <article className="job-card" key={job.id}>
                <div>
                  <div className="job-title-row">
                    <h3>{job.title}</h3>
                    <span>{Math.round(job.match_score ?? 0)}%</span>
                  </div>
                  <p>{job.company} · {job.location || "Location open"} · {job.source}</p>
                  <div className="chips">
                    {(job.skills || []).slice(0, 5).map((skill) => (
                      <span key={skill}>{skill}</span>
                    ))}
                  </div>
                </div>
                <div className="job-actions">
                  <a href={job.url} target="_blank" rel="noreferrer">Open</a>
                  <button
                    className="primary"
                    disabled={appliedJobIds.has(job.id) || busy === `apply-${job.id}`}
                    onClick={() => applyToJob(job.id)}
                  >
                    {busy === `apply-${job.id}` ? <Loader2 className="spin" size={16} /> : <Send size={16} />}
                    {appliedJobIds.has(job.id) ? "Prepared" : "Prepare"}
                  </button>
                </div>
              </article>
            ))}
            {!jobs.length && <Empty label="No jobs at this score yet" />}
          </div>
        </div>

        <div className="panel">
          <h2>Resumes</h2>
          <ResumeUpload token={token} onDone={() => refreshAll()} />
          <div className="compact-list">
            {resumes.map((resume) => (
              <p key={resume.id}>
                <FileText size={16} /> {resume.label}
                {resume.is_default && <span>Default</span>}
              </p>
            ))}
          </div>
        </div>

        <div className="panel">
          <h2>Portal Credentials</h2>
          <CredentialForm token={token} onDone={() => refreshAll()} />
          <div className="compact-list">
            {credentials.map((credential) => (
              <p key={credential.id}>
                <KeyRound size={16} /> {credential.portal}
                <span>{credential.username}</span>
              </p>
            ))}
          </div>
        </div>

        <div className="panel">
          <h2>Applications</h2>
          <div className="compact-list">
            {applications.map((application) => (
              <p key={application.id}>
                <Send size={16} /> Job #{application.job_id}
                <select
                  value={application.status}
                  onChange={(event) => updateApplication(application.id, event.target.value)}
                  disabled={busy === `status-${application.id}`}
                >
                  {statuses.map((status) => (
                    <option value={status} key={status}>{status}</option>
                  ))}
                </select>
              </p>
            ))}
            {!applications.length && <Empty label="No prepared applications" />}
          </div>
        </div>

        <div className="panel">
          <h2>Pipeline</h2>
          <BarChart values={metrics?.status_breakdown || {}} />
          <h2>Score Bands</h2>
          <BarChart values={charts?.match_score_distribution || {}} />
        </div>
      </section>
    </main>
  );
}

function Metric({ icon, label, value }: { icon: ReactNode; label: string; value: number }) {
  return (
    <div className="metric">
      <div>{icon}</div>
      <p>{label}</p>
      <strong>{value}</strong>
    </div>
  );
}

function Empty({ label }: { label: string }) {
  return <p className="empty">{label}</p>;
}

function BarChart({ values }: { values: Record<string, number> }) {
  const max = Math.max(1, ...Object.values(values));
  return (
    <div className="bars">
      {Object.entries(values).map(([label, value]) => (
        <div className="bar-row" key={label}>
          <span>{label}</span>
          <div><i style={{ width: `${(value / max) * 100}%` }} /></div>
          <strong>{value}</strong>
        </div>
      ))}
    </div>
  );
}

function ResumeUpload({ token, onDone }: { token: string; onDone: () => void }) {
  const [label, setLabel] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [isDefault, setIsDefault] = useState(true);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) return;
    setBusy(true);
    const form = new FormData();
    form.set("label", label || file.name);
    form.set("is_default", String(isDefault));
    form.set("file", file);
    try {
      await api<Resume>("/resumes", { method: "POST", token, body: form });
      setLabel("");
      setFile(null);
      onDone();
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="form-stack compact-form" onSubmit={submit}>
      <input placeholder="Label" value={label} onChange={(event) => setLabel(event.target.value)} />
      <input type="file" onChange={(event) => setFile(event.target.files?.[0] || null)} />
      <label className="checkline">
        <input type="checkbox" checked={isDefault} onChange={(event) => setIsDefault(event.target.checked)} />
        Default
      </label>
      <button className="primary" disabled={!file || busy}>
        {busy ? <Loader2 className="spin" size={16} /> : <Upload size={16} />} Upload
      </button>
    </form>
  );
}

function CredentialForm({ token, onDone }: { token: string; onDone: () => void }) {
  const [portal, setPortal] = useState(portals[0]);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await api<Credential>("/credentials", {
      method: "PUT",
      token,
      body: JSON.stringify({ portal, username, password })
    });
    setUsername("");
    setPassword("");
    onDone();
  }

  return (
    <form className="form-stack compact-form" onSubmit={submit}>
      <select value={portal} onChange={(event) => setPortal(event.target.value)}>
        {portals.map((value) => <option key={value} value={value}>{value}</option>)}
      </select>
      <input placeholder="Username" value={username} onChange={(event) => setUsername(event.target.value)} />
      <input
        placeholder="Password"
        type="password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <button className="primary">
        <KeyRound size={16} /> Save
      </button>
    </form>
  );
}
