"use client";
import { useEffect, useMemo, useState } from "react";
import { Activity, BriefcaseBusiness, Building2, CloudDownload, Database, Filter, LayoutDashboard, RefreshCw, Search, Settings2, Target, Clock3, ExternalLink, Moon, Sun } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
type Job = {id:number;title:string;company_name:string;category:string;seniority:string|null;employment_type:string|null;salary_text:string|null;remote_status:string;posted_at:string|null;posting_date_verified:boolean;discovered_at:string;source_name:string;original_url:string;application_url:string|null;lead_score:number;lead_priority:string;lead_status:string;notes:string};
type Metrics = {total_jobs:number;posted_24h:number;posted_48h:number;posted_72h:number;fully_remote:number;high_priority:number;with_salary:number;active_jobs:number;companies:number;sources:number};
const fmt = (d:string|null) => d ? new Date(d).toLocaleString() : "Date unverified";
export default function Home() {
  const [jobs,setJobs] = useState<Job[]>([]), [metrics,setMetrics] = useState<Metrics|null>(null);
  const [query,setQuery] = useState(""), [range,setRange] = useState("all"), [remote,setRemote] = useState(""), [category,setCategory] = useState("");
  const [busy,setBusy] = useState(false), [dark,setDark] = useState(true), [message,setMessage] = useState("");
  const [status,setStatus] = useState(""), [minScore,setMinScore] = useState("0");
  async function load() {
    const params = new URLSearchParams({limit:"150",date_range:range,min_score:minScore});
    if(query) params.set("q",query); if(remote) params.set("remote",remote); if(category) params.set("category",category); if(status) params.set("status",status);
    const [m,j] = await Promise.all([fetch(`${API}/api/dashboard`),fetch(`${API}/api/jobs?${params}`)]);
    if(!m.ok || !j.ok) throw new Error("API unavailable. Check that the backend is running.");
    setMetrics(await m.json()); setJobs(await j.json());
  }
  useEffect(()=>{load().catch(e=>setMessage(e.message));},[range,remote,category,status,minScore]);
  async function collect() {
    setBusy(true); setMessage("Collecting from enabled public sources…");
    try { const r=await fetch(`${API}/api/collection/run`,{method:"POST"}); const data=await r.json(); if(!r.ok) throw new Error(data.detail||"Collection failed"); setMessage(`Collection ${data.status}: ${data.inserted} new, ${data.updated} updated, ${data.errors} source errors.`); await load(); }
    catch(e){setMessage(e instanceof Error?e.message:"Collection failed");} finally{setBusy(false);}
  }
  async function updateStatus(id:number, value:string) {
    await fetch(`${API}/api/jobs/${id}`,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({lead_status:value})}); await load();
  }
  const cards = metrics ? [
    ["Total jobs",metrics.total_jobs,<BriefcaseBusiness size={17}/> , "All active records"],
    ["Posted <24h",metrics.posted_24h,<Clock3 size={17}/>,"Verified posting timestamps"],
    ["Posted <72h",metrics.posted_72h,<Activity size={17}/>,"Freshness window"],
    ["Fully remote USA",metrics.fully_remote,<Target size={17}/>,"Explicit USA remote match"],
    ["High priority",metrics.high_priority,<Target size={17}/>,"Score 75 or higher"],
    ["Companies",metrics.companies,<Building2 size={17}/>,"Distinct employers"],
  ] as any[] : [];
  const visibleJobs = useMemo(()=>jobs,[jobs]);
  return <main className={dark?"shell dark":"shell light"}>
    <aside className="sidebar">
      <div className="brand"><div className="brandmark">JI</div><div><b>Job Intelligence</b><small>USA REMOTE IT</small></div></div>
      <div className="navlabel">WORKSPACE</div>
      <a className="nav active"><LayoutDashboard size={17}/> Overview</a>
      <a className="nav"><BriefcaseBusiness size={17}/> Job leads <span>{metrics?.total_jobs??"—"}</span></a>
      <a className="nav"><Target size={17}/> Priority queue</a>
      <a className="nav"><Building2 size={17}/> Companies</a>
      <div className="navlabel">SYSTEM</div>
      <a className="nav"><Database size={17}/> Data sources</a>
      <a className="nav"><Settings2 size={17}/> Settings</a>
      <div className="sidebarBottom"><div className="statusDot"/> API workspace <small>Local MVP</small></div>
    </aside>
    <section className="content">
      <header className="topbar"><div><div className="eyebrow">INTELLIGENCE WORKSPACE / OVERVIEW</div><h1>Remote IT job pipeline</h1><p>Discover fresh opportunities. Prioritize what matters. Manage every lead.</p></div><div className="topActions"><button className="iconBtn" onClick={()=>setDark(!dark)} title="Toggle theme">{dark?<Sun size={17}/>:<Moon size={17}/>}</button><button className="button primary" onClick={collect} disabled={busy}><RefreshCw size={16} className={busy?"spin":""}/>{busy?"Collecting":"Run collection"}</button></div></header>
      {message && <div className="notice">{message}<button onClick={()=>setMessage("")}>×</button></div>}
      <div className="sectionHead"><div><h2>Pipeline snapshot</h2><span>Live metrics from PostgreSQL</span></div><span className="live"><i/> DATABASE CONNECTED WHEN API IS AVAILABLE</span></div>
      <div className="metrics">{cards.map(([label,value,icon,sub])=><div className="metric" key={label}><div className="metricTop"><span>{label}</span><span className="metricIcon">{icon}</span></div><strong>{value.toLocaleString()}</strong><small>{sub}</small></div>)}</div>
      <div className="sectionHead tableHead"><div><h2>Job lead intelligence</h2><span>{visibleJobs.length} records in current result set</span></div><div className="exportBtns"><a href={`${API}/api/exports/jobs.csv?date_range=${range}&min_score=${minScore}`}>CSV export</a><a href={`${API}/api/exports/jobs.xlsx?date_range=${range}&min_score=${minScore}`}><CloudDownload size={14}/> Excel export</a></div></div>
      <div className="filters">
        <div className="searchbox"><Search size={16}/><input placeholder="Search title, company or description…" value={query} onChange={e=>setQuery(e.target.value)} onKeyDown={e=>e.key==="Enter"&&load()}/></div>
        <select value={range} onChange={e=>setRange(e.target.value)}><option value="all">Any posting date</option><option value="24h">Last 24 hours</option><option value="48h">Last 48 hours</option><option value="72h">Last 72 hours</option><option value="7d">Last 7 days</option><option value="30d">Last 30 days</option></select>
        <select value={remote} onChange={e=>setRemote(e.target.value)}><option value="">All remote statuses</option><option>Fully remote USA</option><option>Remote - eligibility unclear</option><option>Unverified</option></select>
        <select value={category} onChange={e=>setCategory(e.target.value)}><option value="">All categories</option><option>Software Development</option><option>AI & Machine Learning</option><option>Cloud & DevOps</option><option>Technical Leadership</option><option>Other IT</option></select>
        <select value={status} onChange={e=>setStatus(e.target.value)}><option value="">All lead statuses</option>{["New","Not Reviewed","Qualified","High Priority","Application Pending","Applied","Recruiter Contacted","Interview Scheduled","Rejected","Expired","Archived"].map(x=><option key={x}>{x}</option>)}</select>
        <select value={minScore} onChange={e=>setMinScore(e.target.value)}><option value="0">Any score</option><option value="60">Score 60+</option><option value="75">Score 75+</option><option value="90">Score 90+</option></select>
      </div>
      <div className="tableWrap"><table><thead><tr><th>ROLE / COMPANY</th><th>REMOTE / CATEGORY</th><th>POSTED</th><th>SOURCE</th><th>SCORE</th><th>LEAD STATUS</th><th>APPLY</th></tr></thead><tbody>
        {visibleJobs.map(j=><tr key={j.id}><td><b className="jobTitle">{j.title}</b><span className="company">{j.company_name}</span>{j.salary_text&&<span className="salary">{j.salary_text}</span>}</td><td><span className={j.remote_status==="Fully remote USA"?"pill green":"pill"}>{j.remote_status}</span><span className="subcell">{j.category}</span></td><td><span>{fmt(j.posted_at)}</span><span className="subcell">{j.posting_date_verified?"Source date verified":"Date unverified"}</span></td><td>{j.source_name}</td><td><span className={`score ${j.lead_score>=75?"good":j.lead_score>=60?"mid":""}`}>{j.lead_score}</span></td><td><select className="statusSelect" value={j.lead_status} onChange={e=>updateStatus(j.id,e.target.value)}>{["New","Not Reviewed","Qualified","High Priority","Application Pending","Applied","Recruiter Contacted","Interview Scheduled","Interview Completed","Follow-up Required","Rejected","Expired","Archived"].map(x=><option key={x}>{x}</option>)}</select></td><td>{j.application_url?<a className="apply" href={j.application_url} target="_blank" rel="noreferrer">Open <ExternalLink size={12}/></a>:<span className="subcell">Unavailable</span>}</td></tr>)}
        {!visibleJobs.length&&<tr><td colSpan={7} className="empty"><Filter size={22}/><b>No matching job records</b><span>Run collection or adjust your filters. No sample jobs are inserted.</span></td></tr>}
      </tbody></table></div>
      <footer><span>USA Remote IT Job Intelligence · MVP</span><span>Public feeds only · Posting dates are explicitly verified or marked unverified</span></footer>
    </section>
  </main>;
}
