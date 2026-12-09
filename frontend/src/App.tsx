import { useEffect, useMemo, useState } from "react";
import { Routes, Route, Link, useNavigate, useParams } from "react-router-dom";
import {
  LayoutDashboard, PlusCircle, FolderOpen, Radar, Settings as SettingsIcon, Moon, Sun,
  Search, Trash2, Copy, Download, Save, RotateCcw, CheckCircle2,
  AlertTriangle, CircleHelp, GitBranch, FileText, ChevronRight,
} from "lucide-react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

type Brief = {
  id: number; title: string; category: string; status: string;
  original_request: string; generated_brief: Record<string, string>;
  edited_brief: Record<string, string>; requirements: any[];
  ambiguities: any[]; dependencies: any[]; questions: any[];
  decisions: any[]; versions: any[]; created_at: string;
};

async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });
  if (!response.ok) throw new Error((await response.json()).detail || "Request failed");
  return response.json();
}

function Shell({ children }: { children: React.ReactNode }) {
  const [dark, setDark] = useState(false);
  useEffect(() => { document.documentElement.classList.toggle("dark", dark); }, [dark]);
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" to="/"><span className="brand-mark"><FileText size={18}/></span><span>BriefReady</span></Link>
        <nav>
          <Link to="/"><LayoutDashboard/>Overview</Link>
          <Link to="/new"><PlusCircle/>New Analysis</Link>
          <Link to="/briefs"><FolderOpen/>My Briefs</Link>
          <Link to="/intelligence"><Radar/>Requirement Intelligence</Link>
        </nav>
        <Link className="settings" to="/settings"><SettingsIcon/>Settings</Link>
      </aside>
      <main>
        <header className="topbar">
          <div><p className="eyebrow">BriefReady workspace</p></div>
          <button className="icon-button" aria-label="Toggle theme" onClick={() => setDark(v => !v)}>
            {dark ? <Sun/> : <Moon/>}
          </button>
        </header>
        <div className="content">{children}</div>
      </main>
    </div>
  );
}

function Dashboard() {
  const [briefs, setBriefs] = useState<Brief[]>([]);
  const [error, setError] = useState("");
  useEffect(() => { api<Brief[]>("/api/briefs").then(setBriefs).catch(e => setError(e.message)); }, []);
  const metrics = useMemo(() => ({
    total: briefs.length,
    confirmed: briefs.reduce((n, b) => n + b.requirements.filter(r => r.status === "confirmed").length, 0),
    unresolved: briefs.reduce((n, b) => n + b.requirements.filter(r => r.status !== "confirmed").length, 0),
    critical: briefs.reduce((n, b) => n + b.ambiguities.filter(a => a.severity === "CRITICAL").length, 0),
  }), [briefs]);
  return (
    <Shell>
      <div className="page-heading">
        <div><p className="eyebrow">Overview</p><h1>Turn unclear requests into clear project agreements.</h1></div>
        <Link className="primary" to="/new"><PlusCircle/>New analysis</Link>
      </div>
      {error && <div className="error">Could not load dashboard: {error}</div>}
      <div className="metrics">
        {[
          ["Total analyses", metrics.total, "briefs"],
          ["Confirmed requirements", metrics.confirmed, "explicitly supported"],
          ["Unresolved decisions", metrics.unresolved, "need clarification"],
          ["Critical ambiguities", metrics.critical, "scope-changing"],
        ].map(([label, value, note]) => <article className="metric" key={String(label)}>
          <span>{label}</span><strong>{value}</strong><small>{note}</small>
        </article>)}
      </div>
      <section className="panel">
        <div className="section-title"><div><p className="eyebrow">Recent activity</p><h2>Recent analyses</h2></div></div>
        {briefs.length === 0 ? <div className="empty"><FolderOpen/><h3>No saved analyses yet</h3><p>Create your first evidence-backed project brief.</p><Link className="primary" to="/new">Start analysis</Link></div> :
          <div className="brief-list">{briefs.map(b => <Link className="brief-row" to={`/brief/${b.id}`} key={b.id}>
            <span className="document-icon"><FileText/></span><div><strong>{b.title}</strong><small>{b.category || "General"} · {new Date(b.created_at).toLocaleDateString()}</small></div>
            <span className="badge neutral">{b.status}</span><ChevronRight/>
          </Link>)}</div>}
      </section>
    </Shell>
  );
}

function NewAnalysis() {
  const [request, setRequest] = useState("");
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const samples = [
    "Build a modern e-commerce website with login, payment and admin dashboard.",
    "Create a simple college management system for students and faculty. It should be fast and easy to use.",
    "Create a professional portfolio website with my projects and contact details.",
  ];
  async function submit() {
    if (request.trim().length < 10) { setError("Enter at least 10 characters."); return; }
    setLoading(true); setError("");
    try {
      const result = await api<{brief: Brief}>("/api/analyze", {method:"POST", body: JSON.stringify({request,title,category})});
      navigate(`/brief/${result.brief.id}`);
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  }
  return <Shell><div className="page-heading"><div><p className="eyebrow">New analysis</p><h1>Analyze a project request</h1></div></div>
    <div className="analysis-grid">
      <section className="panel form-panel">
        <label>Project title <span>Optional</span></label><input value={title} onChange={e=>setTitle(e.target.value)} placeholder="For example, Acme ecommerce platform"/>
        <label>Project category <span>Optional</span></label><select value={category} onChange={e=>setCategory(e.target.value)}><option value="">Select category</option><option>Website</option><option>Mobile application</option><option>Business system</option><option>Other</option></select>
        <label>Project request <span>{request.length}/10000</span></label><textarea value={request} onChange={e=>setRequest(e.target.value)} maxLength={10000} placeholder="Paste the client's project request here..."/>
        {error && <div className="error">{error}</div>}
        <div className="actions"><button className="secondary" onClick={()=>setRequest("")}>Clear</button><button className="primary" onClick={submit} disabled={loading}>{loading ? "Analyzing..." : "Analyze request"}</button></div>
      </section>
      <aside className="panel sample-panel"><h2>Sample requests</h2>{samples.map(s=><button key={s} onClick={()=>setRequest(s)}><span>{s}</span><ChevronRight/></button>)}</aside>
    </div>
  </Shell>;
}

function BriefView() {
  const { id } = useParams();
  const [brief, setBrief] = useState<Brief|null>(null);
  const [tab, setTab] = useState("Overview");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  useEffect(() => { api<Brief>(`/api/briefs/${id}`).then(setBrief).catch(e=>setError(e.message)); }, [id]);
  async function save() {
    if (!brief) return;
    try { setBrief(await api<Brief>(`/api/briefs/${id}`, {method:"PUT", body:JSON.stringify({edited_brief:JSON.stringify(brief.edited_brief),title:brief.title,status:"Saved"})})); }
    catch(e:any){setError(e.message)}
  }
  async function remove() {
    if (!brief || !confirm("Delete this brief?")) return;
    await api(`/api/briefs/${id}`, {method:"DELETE"});
    navigate("/briefs");
  }
  async function download(format: "markdown"|"pdf") {
    const response = await fetch(`${API}/api/briefs/${id}/export?format=${format}`, {method:"POST"});
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href=url;a.download=`brief-${id}.${format==="pdf"?"pdf":"md"}`;a.click();URL.revokeObjectURL(url);
  }
  if (error) return <Shell><div className="error">{error}</div></Shell>;
  if (!brief) return <Shell><div className="loading">Loading analysis...</div></Shell>;
  const counts = {
    Confirmed: brief.requirements.filter(r=>r.status==="confirmed").length,
    Unclear: brief.requirements.filter(r=>r.status==="unclear").length,
    Missing: brief.requirements.filter(r=>r.status==="missing").length,
  };
  return <Shell>
    <div className="page-heading"><div><p className="eyebrow">Analysis</p><h1>{brief.title}</h1></div><div className="actions"><button className="icon-button" title="Delete" onClick={remove}><Trash2/></button><button className="secondary" onClick={()=>download("markdown")}><Download/>Markdown</button><button className="primary" onClick={save}><Save/>Save brief</button></div></div>
    <div className="notice"><AlertTriangle/>AI-generated analysis is a draft. Review all requirements and confirm unresolved decisions before beginning development.</div>
    <div className="tabs">{["Overview","Requirements","Ambiguities","Dependencies","Project Brief","Client Questions","Change History"].map(t=><button className={tab===t?"active":""} onClick={()=>setTab(t)} key={t}>{t}</button>)}</div>
    {tab==="Overview" && <>
      <div className="metrics compact">{Object.entries(counts).map(([k,v])=><article className="metric" key={k}><span>{k} requirements</span><strong>{v}</strong></article>)}<article className="metric"><span>Critical ambiguities</span><strong>{brief.ambiguities.filter(a=>a.severity==="CRITICAL").length}</strong></article></div>
      <div className="result-grid"><section className="panel source"><p className="eyebrow">Original client request</p><p>{brief.original_request}</p></section><section className="panel"><p className="eyebrow">Requirement snapshot</p>{brief.requirements.slice(0,8).map(r=><div className="requirement" key={r.id}><div><span className={`badge ${r.status}`}>{r.status}</span><strong>{r.text}</strong></div>{r.evidence && <small>Evidence: “{r.evidence}”</small>}</div>)}</section></div>
    </>}
    {tab==="Requirements" && <section className="panel"><table><thead><tr><th>Requirement</th><th>Category</th><th>Status</th><th>Evidence</th></tr></thead><tbody>{brief.requirements.map(r=><tr key={r.id}><td>{r.text}</td><td>{r.category}</td><td><span className={`badge ${r.status}`}>{r.status}</span></td><td>{r.evidence || "Absent — missing"}</td></tr>)}</tbody></table></section>}
    {tab==="Ambiguities" && <div className="card-grid">{brief.ambiguities.map(a=><article className="panel insight" key={a.id}><span className={`badge ${a.severity.toLowerCase()}`}>{a.severity}</span><h3>{a.phrase}</h3><p><strong>Why:</strong> {a.why}</p><p><strong>Needed:</strong> {a.needed}</p><p><strong>Impact:</strong> {a.impact}</p><button className="secondary" onClick={()=>navigator.clipboard.writeText(a.question)}><Copy/>Copy question</button></article>)}</div>}
    {tab==="Dependencies" && <div className="card-grid">{brief.dependencies.map(d=><article className="panel insight" key={d.id}><GitBranch/><h3>{d.decision}</h3><p><strong>Potential areas:</strong> {d.affected}</p><p><strong>Reason:</strong> {d.reason}</p><small>Potential impact, not confirmed scope</small></article>)}</div>}
    {tab==="Project Brief" && (
      <section className="panel brief-editor">
        <div className="section-title">
          <div><p className="eyebrow">Editable brief</p><h2>Project agreement</h2></div>
          <button className="secondary" onClick={()=>setBrief({...brief,edited_brief:{...brief.generated_brief}})}>
            <RotateCcw/>Restore generated
          </button>
        </div>
        {Object.entries(brief.edited_brief).map(([key,value])=>(
          <label key={key}>{key}
            <textarea
              value={value}
              onChange={e=>setBrief({...brief,edited_brief:{...brief.edited_brief,[key]:e.target.value}})}
            />
          </label>
        ))}
      </section>
    )}
    {tab==="Client Questions" && <section className="panel"><div className="section-title"><div><p className="eyebrow">Clarifications</p><h2>Client questions</h2></div><button className="secondary" onClick={()=>navigator.clipboard.writeText(brief.questions.map(q=>q.text).join("\n"))}><Copy/>Copy all</button></div>{brief.questions.map(q=><article className="question" key={q.id}><div><span className={`badge ${q.priority.toLowerCase()}`}>{q.priority}</span><strong>{q.text}</strong><small>{q.related}</small></div><button className="icon-button" onClick={()=>navigator.clipboard.writeText(q.text)}><Copy/></button></article>)}</section>}
    {tab==="Change History" && <section className="panel">{brief.versions.length ? brief.versions.map(v=><article className="question" key={v.id}><RotateCcw/><div><strong>{v.note}</strong><small>{new Date(v.created_at).toLocaleString()}</small></div></article>) : <div className="empty"><CircleHelp/><h3>No version changes yet</h3><p>Saving an edit creates a new version.</p></div>}</section>}
  </Shell>;
}

function BriefList() {
  const [briefs,setBriefs]=useState<Brief[]>([]);const [search,setSearch]=useState("");
  useEffect(()=>{api<Brief[]>("/api/briefs").then(setBriefs)},[]);
  const filtered=briefs.filter(b=>b.title.toLowerCase().includes(search.toLowerCase()));
  return <Shell><div className="page-heading"><div><p className="eyebrow">Library</p><h1>My Briefs</h1></div><Link className="primary" to="/new"><PlusCircle/>New analysis</Link></div><div className="toolbar"><div className="search"><Search/><input placeholder="Search briefs" value={search} onChange={e=>setSearch(e.target.value)}/></div></div><section className="panel brief-list">{filtered.map(b=><Link className="brief-row" to={`/brief/${b.id}`} key={b.id}><span className="document-icon"><FileText/></span><div><strong>{b.title}</strong><small>{b.category||"General"} · {new Date(b.created_at).toLocaleDateString()}</small></div><span className="badge neutral">{b.status}</span><ChevronRight/></Link>)}</section></Shell>;
}

function Intelligence() {
  return <Shell><div className="page-heading"><div><p className="eyebrow">Intelligence</p><h1>Requirement Intelligence</h1></div></div><section className="panel empty"><Radar/><h3>Evidence-first workspace</h3><p>Open an analysis to inspect ambiguities and potential dependencies.</p></section></Shell>
}
function Settings() {return <Shell><div className="page-heading"><div><p className="eyebrow">Configuration</p><h1>Settings</h1></div></div><section className="panel"><h2>Local demonstration mode</h2><p>This MVP runs locally and does not require a Gemini API key. Requests are analyzed using transparent rule-based evidence checks.</p></section></Shell>}

export default function App(){return <Routes><Route path="/" element={<Dashboard/>}/><Route path="/new" element={<NewAnalysis/>}/><Route path="/briefs" element={<BriefList/>}/><Route path="/brief/:id" element={<BriefView/>}/><Route path="/intelligence" element={<Intelligence/>}/><Route path="/settings" element={<Settings/>}/></Routes>}
