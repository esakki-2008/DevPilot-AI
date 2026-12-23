import { useState, type FormEvent, type ReactNode } from 'react'
import { Activity, ArrowUpRight, Bot, Check, ChevronDown, CircleHelp, Code2, Command, Copy, GitBranch, Github, LayoutDashboard, LoaderCircle, LockKeyhole, Search, ShieldCheck, Sparkles, Terminal, Zap, AlertTriangle, Info, ExternalLink } from 'lucide-react'

type Finding = { severity: string; title: string; detail: string; file: string; line?: number }
type RepoFile = { path: string; size: number };
type Report = { full_name: string; description: string | null; default_branch: string; stars: number; language: string | null; files_scanned: number; findings: Finding[]; languages: Record<string, number>; files: RepoFile[]; file_list_truncated: boolean }
type Analysis = { repository: string; analyzed_ref: string; health_score: number; health_label: string; files_analyzed: number; files_available: number; truncated: boolean; ai_review: string | null; ai_review_status: string; summary: { high: number; medium: number; info: number }; findings: Finding[]; limitations: string[]; signals: { architecture: { signals: string[]; note: string }; dependencies: { manifests: string[]; inventory: { name: string; version: string; manifest: string; group: string }[] }; api: { route_signals: string[] }; database: { technology_signals: string[] }; authentication: { technology_signals: string[] }; testing: { test_paths: string[] }; documentation: { readme_detected: boolean }; deployment: { ci_detected: boolean; deployment_files: string[] } } }
const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api'

export default function App() {
  const [repoUrl, setRepoUrl] = useState('')
  const [report, setReport] = useState<Report | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [active, setActive] = useState('Overview')
  const [question, setQuestion] = useState('Explain this code and suggest improvements.')
  const [codeSnippet, setCodeSnippet] = useState('')
  const [aiAnswer, setAiAnswer] = useState('')
  const [aiError, setAiError] = useState('')
  const [aiLoading, setAiLoading] = useState(false)
  const [changeTask, setChangeTask] = useState('Add input validation and clearer error handling.')
  const [changePath, setChangePath] = useState('src/example.py')
  const [changeCode, setChangeCode] = useState('')
  const [changeProposal, setChangeProposal] = useState('')
  const [changeError, setChangeError] = useState('')
  const [changeLoading, setChangeLoading] = useState(false)
  const [proposalCopied, setProposalCopied] = useState(false)
  const [copyError, setCopyError] = useState('')
  const [selectedRepoFile, setSelectedRepoFile] = useState('')
  const [fileLoading, setFileLoading] = useState(false)
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [analysisLoading, setAnalysisLoading] = useState(false)
  const [analysisError, setAnalysisError] = useState('')
  const [prNumber, setPrNumber] = useState('')
  const [prReview, setPrReview] = useState<any>(null)
  const [prReviewError, setPrReviewError] = useState('')
  const [prReviewLoading, setPrReviewLoading] = useState(false)
  const [publishedReview, setPublishedReview] = useState<any>(null)
  const [githubToken, setGithubToken] = useState('')
  const [geminiApiKey, setGeminiApiKey] = useState('')
  const [publishReviewError, setPublishReviewError] = useState('')
  const [publishReviewLoading, setPublishReviewLoading] = useState(false)
  const [applyFixLoading, setApplyFixLoading] = useState(false)
  const [applyFixError, setApplyFixError] = useState('')
  const [appliedFixPR, setAppliedFixPR] = useState<any>(null)

  async function apiFetch(input: RequestInfo | URL, init: RequestInit = {}) {
    const headers = new Headers(init.headers)
    const requestUrl = new URL(input.toString(), window.location.origin)
    const apiOrigin = new URL(API, window.location.origin).origin
    // Never attach provider credentials to an arbitrary third-party URL.
    if (requestUrl.origin === apiOrigin) {
      if (githubToken) headers.set('X-GitHub-Token', githubToken)
      if (geminiApiKey) headers.set('X-Gemini-Api-Key', geminiApiKey)
    }
    return fetch(input, { ...init, headers })
  }

  async function reviewPullRequest(e: FormEvent) {
    e.preventDefault(); setPrReviewError(''); setPrReview(null)
    const number = Number(prNumber)
    if (!repoUrl.trim() || !Number.isInteger(number) || number < 1) { setPrReviewError('Enter a repository URL and a valid positive PR number.'); return }
    setPrReviewLoading(true)
    try {
      const response = await apiFetch(API + '/assistant/review-pr', { method:'POST', headers:{'Content-Type':'application/json','X-GitHub-Token':githubToken,'X-Gemini-Api-Key':geminiApiKey}, body:JSON.stringify({repository_url:repoUrl.trim(), pr_number:number}) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Pull request review failed.')
      setPrReview(data)
    } catch (err) { setPrReviewError(err instanceof Error ? err.message : 'Could not complete the pull request review.') }
    finally { setPrReviewLoading(false) }
  }
  async function publishReview() {
    if (!repoUrl.trim() || !Number.isInteger(Number(prNumber)) || Number(prNumber) < 1) {
      setPublishReviewError('Enter a repository URL and valid PR number first.'); return
    }
    if (!window.confirm('Publish a DevPilot AI COMMENT review with inline findings to this GitHub pull request? This will create a visible review on GitHub.')) return
    setPublishReviewError(''); setPublishedReview(null); setPublishReviewLoading(true)
    try {
      const response = await apiFetch(API + '/assistant/publish-review', { method:'POST', headers:{'Content-Type':'application/json','X-GitHub-Token':githubToken,'X-Gemini-Api-Key':geminiApiKey}, body:JSON.stringify({repository_url:repoUrl.trim(), pr_number:Number(prNumber)}) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not publish GitHub review.')
      setPublishedReview(data)
    } catch (err) { setPublishReviewError(err instanceof Error ? err.message : 'Could not publish GitHub review.') }
    finally { setPublishReviewLoading(false) }
  }

  async function applyApprovedFix() {
    if (!prReview?.fix_diff || !prReview?.head_sha) return
    if (!githubToken) { setApplyFixError('Connect your GitHub token in Settings first.'); return }
    if (!window.confirm('Create a new fix branch and follow-up pull request from this exact proposed one-file patch? No tests will be run and the new PR will require your review.')) return
    setApplyFixError(''); setAppliedFixPR(null); setApplyFixLoading(true)
    try {
      const response = await apiFetch(API + '/assistant/apply-fix', { method:'POST', headers:{'Content-Type':'application/json','X-GitHub-Token':githubToken,'X-Gemini-Api-Key':geminiApiKey}, body:JSON.stringify({repository_url:repoUrl.trim(), pr_number:Number(prNumber), expected_head_sha:prReview.head_sha, fix_diff:prReview.fix_diff}) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not create the proposed fix pull request.')
      setAppliedFixPR(data)
    } catch (err) { setApplyFixError(err instanceof Error ? err.message : 'Could not apply the proposed fix.') }
    finally { setApplyFixLoading(false) }
  }

  async function inspectRepo(e: FormEvent) {
    e.preventDefault(); setError(''); setReport(null); setSelectedRepoFile('')
    if (!repoUrl.trim()) { setError('Paste a GitHub repository URL to get started.'); return }
    setLoading(true)
    try {
      const response = await apiFetch(`${API}/repositories/inspect`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-GitHub-Token': githubToken, 'X-Gemini-Api-Key': geminiApiKey }, body: JSON.stringify({ url: repoUrl.trim() }) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Repository inspection failed.')
      setReport(data)
    } catch (err) { setError(err instanceof Error ? err.message : 'Could not reach DevPilot API. Start the backend and try again.') }
    finally { setLoading(false) }
  }

  async function analyzeRepo() {
    setAnalysisError(''); setAnalysis(null)
    if (!repoUrl.trim()) { setAnalysisError('Enter a GitHub repository URL first.'); return }
    setAnalysisLoading(true)
    try {
      const response = await apiFetch(API + '/repositories/analyze', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({url:repoUrl.trim()}) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Whole-repository analysis failed.')
      setAnalysis(data)
    } catch (err) { setAnalysisError(err instanceof Error ? err.message : 'Could not complete repository analysis.') }
    finally { setAnalysisLoading(false) }
  }

  async function loadSelectedFile() {
    if (!report || !selectedRepoFile) return
    setFileLoading(true); setChangeError('')
    try {
      const response = await apiFetch(API + '/repositories/file', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({url:repoUrl.trim(), path:selectedRepoFile, ref:report.default_branch}) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not load repository file.')
      setChangePath(data.path); setChangeCode(data.content); setChangeProposal('')
    } catch (err) { setChangeError(err instanceof Error ? err.message : 'Could not load the selected file.') }
    finally { setFileLoading(false) }
  }

  async function askDevPilot(e: FormEvent) {
    e.preventDefault(); setAiError(''); setAiAnswer(''); setAiLoading(true)
    try {
      const response = await apiFetch(API + '/assistant/ask', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({question, code:codeSnippet}) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'AI request failed.')
      setAiAnswer(data.answer)
    } catch (err) { setAiError(err instanceof Error ? err.message : 'Could not reach the AI assistant.') }
    finally { setAiLoading(false) }
  }

  async function proposeChange(e: FormEvent) {
    e.preventDefault(); setChangeError(''); setChangeProposal(''); setChangeLoading(true)
    try {
      const response = await apiFetch(API + '/assistant/propose-change', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({task:changeTask, file_path:changePath, code:changeCode}) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not generate a change proposal.')
      setChangeProposal(data.proposal)
    } catch (err) { setChangeError(err instanceof Error ? err.message : 'Could not reach the proposal service.') }
    finally { setChangeLoading(false) }
  }
  async function copyProposal() {
    try {
      await navigator.clipboard.writeText(changeProposal)
      setProposalCopied(true); setCopyError('')
      window.setTimeout(() => setProposalCopied(false), 2200)
    } catch { setCopyError('Clipboard access was blocked. Select and copy the proposal text manually.') }
  }
  const high = report?.findings.filter(f => f.severity === 'high').length ?? 0
  const info = report?.findings.filter(f => f.severity === 'info').length ?? 0
  const nav = [{name:'Overview',icon:LayoutDashboard},{name:'Repositories',icon:Github},{name:'AI assistant',icon:Bot},{name:'Activity',icon:Activity}]
  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Command size={20}/></div><div><b>devpilot<span>.ai</span></b><small>ENGINEERING CLOUD</small></div></div>
      <div className="workspace-switch"><div className="workspace-avatar">ER</div><div><b>Personal workspace</b><small>Free plan</small></div><ChevronDown size={15}/></div>
      <div className="nav-label">WORKSPACE</div>
      <nav>{nav.map(item=><button key={item.name} className={`nav-item ${active===item.name?'active':''}`} onClick={()=>setActive(item.name)}><item.icon size={17}/>{item.name}{item.name==='Repositories'&&report&&<span className="nav-dot"/>}</button>)}</nav>
      <div className="nav-label tools-label">DEVELOPER TOOLS</div>
      <nav>{['Code review','Test runs','Security'].map((name,i)=>{const Icon=[Code2,Terminal,ShieldCheck][i];return <button key={name} className="nav-item" onClick={()=>setActive(name)}><Icon size={17}/>{name}</button>})}</nav>
      <div className="sidebar-bottom"><div className="upgrade-card"><div className="upgrade-icon"><Sparkles size={16}/></div><b>Build with confidence</b><p>Connect a repository to start your AI-powered workflow.</p><button onClick={()=>document.getElementById('repo-url')?.focus()}>Add repository <ArrowUpRight size={14}/></button></div><button className="help-link"><CircleHelp size={16}/> Help & feedback</button><div className="profile"><div className="profile-avatar">ER</div><div><b>Personal workspace</b><small>Free workspace</small></div><ChevronDown size={15}/></div></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <b>{active}</b></div><div className="top-actions"><div className="status-pill"><i/> API connection on demand</div><button className="icon-btn" aria-label="Search"><Search size={17}/></button><button className="avatar-small">ER</button></div></header>
      <div className="content">
        <section className="assistant-card" style={{marginBottom:24}}>
          <div className="assistant-title"><div className="assistant-icon"><LockKeyhole size={19}/></div><div><h2>Your API connections (BYOK)</h2><p>Use your own keys. They stay in this browser session and are sent only to your DevPilot backend over HTTPS; they are not saved to your account or server database.</p></div><span className="step-tag">REQUIRED</span></div>
          <div className="assistant-form" style={{gridTemplateColumns:'1fr 1fr'}}>
            <label>Gemini API key<input type="password" value={geminiApiKey} onChange={e=>setGeminiApiKey(e.target.value)} placeholder="Paste your Google AI Studio key" autoComplete="off" /></label>
            <label>GitHub personal access token<input type="password" value={githubToken} onChange={e=>setGithubToken(e.target.value)} placeholder="Paste your fine-grained GitHub token" autoComplete="off" /></label>
          </div>
          <div className="disclaimer"><ShieldCheck size={14}/> Gemini: generate-content access. GitHub: Metadata read, Pull requests read/write, Contents read/write only if you want fix branches. Never paste these keys into chat or commit them.</div>
          <div className="disclaimer"><Info size={14}/> Credentials are held in page memory only and cleared when you refresh or close this page. Use a trusted HTTPS deployment.</div>
        </section>
        <section className="welcome-row"><div><div className="eyebrow"><span className="eyebrow-line"/> YOUR AI ENGINEERING WORKSPACE</div><h1>Ship better code.<br/><em>Think less about the busywork.</em></h1><p className="welcome-copy">Your command center for understanding codebases, catching issues, and building with confidence.</p></div><div className="welcome-art"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="core-glow"><Bot size={42}/></div><span className="float-chip chip-a"><Code2 size={14}/> Code intelligence</span><span className="float-chip chip-b"><ShieldCheck size={14}/> Safer shipping</span></div></section>
        <section className="connect-card"><div className="connect-heading"><div className="connect-icon"><Github size={20}/></div><div><h2>Connect a repository</h2><p>Start with a public GitHub repository. No installation required.</p></div><span className="step-tag">STEP 01</span></div><form className="repo-form" onSubmit={inspectRepo}><div className="input-wrap"><Github size={17}/><input id="repo-url" value={repoUrl} onChange={e=>setRepoUrl(e.target.value)} placeholder="https://github.com/owner/repository" aria-label="GitHub repository URL"/></div><button className="primary-btn" disabled={loading}>{loading?<><LoaderCircle className="spin" size={16}/> Inspecting</>:<>Inspect repository <ArrowUpRight size={16}/></>}</button><button type="button" className="secondary-btn analyze-btn" onClick={analyzeRepo} disabled={analysisLoading}>{analysisLoading?<><LoaderCircle className="spin" size={15}/> Analysing</>:<>Full codebase analysis <Sparkles size={14}/></>}</button></form>{analysisError&&<div className="error-message"><AlertTriangle size={15}/>{analysisError}</div>}{error&&<div className="error-message"><AlertTriangle size={15}/>{error}</div>}<div className="connect-foot"><LockKeyhole size={13}/> Read-only inspection · Your code is not modified <span>•</span> Free to start</div></section>
        <section className="assistant-card">
          <div className="assistant-title"><div className="assistant-icon"><Bot size={19}/></div><div><h2>Ask DevPilot</h2><p>Get code explanations and engineering guidance using your own Gemini API key.</p></div><span className="step-tag">AI PREVIEW</span></div>
          <form onSubmit={askDevPilot} className="assistant-form">
            <label>What do you want to know?<input value={question} onChange={e=>setQuestion(e.target.value)} minLength={3} maxLength={1200} required /></label>
            <label>Code snippet <span className="optional-label">OPTIONAL · UP TO 16,000 CHARACTERS</span><textarea value={codeSnippet} onChange={e=>setCodeSnippet(e.target.value)} maxLength={16000} rows={4} placeholder="Paste a function or a small code snippet for review..." /></label>
            <button className="primary-btn" disabled={aiLoading}>{aiLoading?<><LoaderCircle className="spin" size={16}/> Thinking</>:<>Ask DevPilot <Sparkles size={15}/></>}</button>
          </form>
          {aiError&&<div className="error-message"><AlertTriangle size={15}/>{aiError}</div>}
          {aiAnswer&&<div className="ai-answer"><div><Sparkles size={15}/> DEV PILOT RESPONSE</div><p>{aiAnswer}</p></div>}
          <div className="connect-foot"><LockKeyhole size={13}/> Snippets are sent to Google's Gemini API through your backend. Do not submit secrets or private data. Do not submit secrets or private data.</div>
        </section>
        <section className="assistant-card change-card">
          <div className="assistant-title"><div className="assistant-icon"><GitBranch size={19}/></div><div><h2>Propose a code change</h2><p>Generate a suggested diff for review. Nothing is committed or executed.</p></div><span className="step-tag">HUMAN REVIEW</span></div>
          <form onSubmit={proposeChange} className="assistant-form">
            <label>Load a file from the connected repository<select value={selectedRepoFile} onChange={e=>setSelectedRepoFile(e.target.value)} disabled={!report || report.files.length===0}><option value="">Choose a source file…</option>{report?.files.map(file=><option key={file.path} value={file.path}>{file.path} · {formatBytes(file.size)}</option>)}</select></label><button type="button" className="secondary-btn" onClick={loadSelectedFile} disabled={!report || !selectedRepoFile || fileLoading}>{fileLoading?<><LoaderCircle className="spin" size={15}/> Loading file</>:<>Load selected file into proposal <ArrowUpRight size={14}/></>}</button>{report?.file_list_truncated&&<p className="file-list-note">Showing the first 500 supported source files. Large and binary files are excluded.</p>}
            <label>What should change?<input value={changeTask} onChange={e=>setChangeTask(e.target.value)} minLength={5} maxLength={1200} required /></label>
            <label>Target file path<input value={changePath} onChange={e=>setChangePath(e.target.value)} minLength={1} maxLength={240} required /></label>
            <label>Current file contents <span className="optional-label">UP TO 16,000 CHARACTERS</span><textarea value={changeCode} onChange={e=>setChangeCode(e.target.value)} maxLength={16000} rows={6} required placeholder="Paste the current contents of one file..." /></label>
            <button className="primary-btn" disabled={changeLoading || changeCode.length===0}>{changeLoading?<><LoaderCircle className="spin" size={16}/> Drafting proposal</>:<>Generate change proposal <GitBranch size={15}/></>}</button>
          </form>
          {changeError&&<div className="error-message"><AlertTriangle size={15}/>{changeError}</div>}
          {changeProposal&&<><div className="ai-answer proposal-result"><div className="proposal-result-head"><span><ShieldCheck size={15}/> PROPOSAL · REVIEW BEFORE USE</span><button type="button" className="copy-proposal-btn" onClick={copyProposal}><Copy size={13}/>{proposalCopied ? "Copied" : "Copy proposal"}</button></div><p>{changeProposal}</p></div>{copyError&&<div className="error-message">{copyError}</div>}</>}
          <div className="connect-foot"><LockKeyhole size={13}/> Proposal only · No files changed · No code executed · Human approval required</div>
        </section>
        {analysis&&<section className="report-card analysis-report"><div className="section-heading"><div><div className="eyebrow">WHOLE-REPOSITORY ANALYSIS</div><h2>{analysis.repository}</h2><p>Branch: {analysis.analyzed_ref} · {analysis.files_analyzed} files analysed of {analysis.files_available} available</p></div><div className="health-score"><strong>{analysis.health_score}</strong><span>/100</span><small>{analysis.health_label}</small></div></div><div className="analysis-stats"><span><b>{analysis.summary.high}</b> High</span><span><b>{analysis.summary.medium}</b> Medium</span><span><b>{analysis.summary.info}</b> Informational</span><span><b>{analysis.signals.dependencies.manifests.length}</b> Dependency manifests</span><span><b>{analysis.signals.testing.test_paths.length}</b> Test paths</span></div><div className="analysis-columns"><div><h3>Evidence-backed findings <span>{analysis.findings.length}</span></h3>{analysis.findings.length===0?<p className="file-list-note">No heuristic findings were detected in the analysed source.</p>:<div className="finding-list">{analysis.findings.slice(0,40).map((f,i)=><div className="finding" key={f.file+'-'+f.line+'-'+i}><div className={'finding-icon '+f.severity}><AlertTriangle size={15}/></div><div><b>{f.title}</b><p>{f.detail}</p><small>{f.file}{f.line?' · line '+f.line:''}</small></div><span className={'severity '+f.severity}>{f.severity}</span></div>)}</div>}</div><div className="language-panel"><h3>Project signals</h3><p className="analysis-signal"><b>Architecture entry points</b><br/>{analysis.signals.architecture.signals.join(', ')||'Not detected'}</p><p className="analysis-signal"><b>Dependency manifests</b><br/>{analysis.signals.dependencies.manifests.join(', ')||'Not detected'}</p><p className="analysis-signal"><b>Detected dependencies</b><br/>{analysis.signals.dependencies.inventory.slice(0,20).map(d=>d.name+' '+d.version).join(', ')||'No parsable package list'}</p><p className="analysis-signal"><b>API routes</b><br/>{analysis.signals.api.route_signals.slice(0,8).join(', ')||'Not detected'}</p><p className="analysis-signal"><b>Database signals</b><br/>{analysis.signals.database.technology_signals.slice(0,8).join(', ')||'Not detected'}</p><p className="analysis-signal"><b>Authentication signals</b><br/>{analysis.signals.authentication.technology_signals.slice(0,8).join(', ')||'Not detected'}</p><p className="analysis-signal"><b>Tests</b><br/>{analysis.signals.testing.test_paths.slice(0,12).join(', ')||'Not detected'}</p><p className="analysis-signal"><b>Documentation / CI</b><br/>{analysis.signals.documentation.readme_detected?'README detected':'README missing'} · {analysis.signals.deployment.ci_detected?'CI detected':'CI not detected'}</p></div></div>{analysis.ai_review?<div className="ai-answer"><div><Sparkles size={15}/> GEMINI ENGINEERING REVIEW</div><p>{analysis.ai_review}</p></div>:<div className="disclaimer"><Info size={14}/>{analysis.ai_review_status==='not_configured'?'Gemini review not configured; deterministic repository checks are shown. Add your Gemini key in the API connections panel above for the AI review.':'Gemini review unavailable; deterministic repository checks are shown.'}</div>}{analysis.truncated&&<div className="disclaimer"><Info size={14}/> Analysis was truncated by safety limits. Results do not cover every repository file.</div>}<div className="disclaimer"><Info size={14}/>{analysis.limitations.join(' ')}</div></section>}
        <section className="assistant-card pr-review-card">
          <div className="assistant-title"><div className="assistant-icon"><ShieldCheck size={19}/></div><div><h2>AI Pull Request Reviewer + Auto-Fix</h2><p>Review a public GitHub PR across changed files and generate a proposed patch.</p></div><span className="step-tag">BETA</span></div>
          <form onSubmit={reviewPullRequest} className="assistant-form pr-review-form">
            <label>Pull request number<input type="number" min="1" step="1" value={prNumber} onChange={e=>setPrNumber(e.target.value)} placeholder="e.g. 12" required /></label>
            <p className="file-list-note">GitHub and Gemini credentials are configured in the API connections panel above.</p>
            <button className="primary-btn" disabled={prReviewLoading}>{prReviewLoading?<><LoaderCircle className="spin" size={16}/> Reviewing PR</>:<>Review pull request <Sparkles size={15}/></>}</button>
            <button type="button" className="secondary-btn" onClick={publishReview} disabled={publishReviewLoading}>{publishReviewLoading?<><LoaderCircle className="spin" size={15}/> Publishing</>:<>Publish review comments to GitHub <ExternalLink size={14}/></>}</button>
          </form>
          {prReviewError&&<div className="error-message"><AlertTriangle size={15}/>{prReviewError}</div>}
          {publishReviewError&&<div className="error-message"><AlertTriangle size={15}/>{publishReviewError}</div>}
          {publishedReview&&<div className="ai-answer"><div><Check size={15}/> GITHUB REVIEW PUBLISHED</div><p>{publishedReview.inline_comments_posted} inline comments posted; {publishedReview.findings_skipped} findings skipped because their lines were not in the diff.</p>{publishedReview.review_url&&<a className="outline-btn" href={publishedReview.review_url} target="_blank" rel="noreferrer">View published review <ExternalLink size={13}/></a>}</div>}
          {prReview&&<div className="pr-review-result">
            <div className="section-heading"><div><div className="eyebrow">AI REVIEW · PR #{prReview.pull_request}</div><h2>{prReview.title}</h2><p>{prReview.repository} · {prReview.files_reviewed} files reviewed of {prReview.changed_files_reported}</p></div><a className="outline-btn" href={prReview.url} target="_blank" rel="noreferrer">Open PR <ExternalLink size={13}/></a></div>
            <div className="analysis-stats"><span><b>{String(prReview.risk_level).toUpperCase()}</b> risk</span><span><b>{prReview.findings.length}</b> findings</span><span><b>{prReview.suggested_tests.length}</b> suggested tests</span></div>
            <p className="pr-review-summary">{prReview.summary}</p>
            {prReview.findings.map((finding:any,i:number)=><div className="finding" key={i}><div className="finding-icon"><AlertTriangle size={15}/></div><div><b>{finding.title}</b><p>{finding.explanation}</p><small>{finding.file}{finding.line?" · line "+finding.line:""} · {finding.severity}</small>{finding.evidence&&<pre className="pr-evidence">{finding.evidence}</pre>}{finding.suggested_fix&&<p><b>Suggested fix:</b> {finding.suggested_fix}</p>}</div></div>)}
            {prReview.suggested_tests.map((test:string,i:number)=><p className="analysis-signal" key={i}>Test: {test}</p>)}
            {prReview.fix_diff&&<div className="ai-answer"><div><GitBranch size={15}/> PROPOSED AUTO-FIX · NOT APPLIED</div><pre className="pr-fix-diff">{prReview.fix_diff}</pre><p>{prReview.fix_notes}</p><div className="pr-fix-actions"><button type="button" className="copy-proposal-btn" onClick={()=>navigator.clipboard.writeText(prReview.fix_diff)}><Copy size={13}/> Copy proposed patch</button><button type="button" className="secondary-btn" onClick={applyApprovedFix} disabled={applyFixLoading}>{applyFixLoading?<><LoaderCircle className="spin" size={14}/> Creating fix PR</>:<>Create fix branch + PR <GitBranch size={13}/></>}</button></div>{applyFixError&&<div className="error-message"><AlertTriangle size={14}/>{applyFixError}</div>}{appliedFixPR&&<div className="disclaimer"><Check size={14}/> Fix branch created. <a href={appliedFixPR.pull_request_url} target="_blank" rel="noreferrer">Review follow-up PR #{appliedFixPR.pull_request_number}</a></div>}</div>}
            {prReview.truncated&&<div className="disclaimer"><Info size={14}/> Review coverage was truncated by safety limits.</div>}
            <div className="disclaimer"><LockKeyhole size={14}/> Human approval required for every write · No tests executed · No approvals or merges performed.</div>
          </div>}
          <div className="connect-foot"><LockKeyhole size={13}/> Uses the repository URL above · Open PRs accessible to your GitHub token · Up to 20 changed files. Publishing uses your own GitHub token.</div>
        </section>
        <section className="metrics-grid"><Metric icon={<Github size={17}/>} label="Repositories" value={report?'01':'—'} note={report?'1 inspected':'Connect your first repo'}/><Metric icon={<ShieldCheck size={17}/>} label="Security flags" value={report?String(high):'—'} note={report?'Possible credential patterns':'Awaiting repository scan'} tone={high?'warning':''}/><Metric icon={<Code2 size={17}/>} label="Files inspected" value={report?String(report.files_scanned):'—'} note={report?'Static source scan':'No scan performed yet'}/><Metric icon={<Zap size={17}/>} label="Code markers" value={report?String(info):'—'} note={report?'TODOs and FIXMEs':'Awaiting repository scan'}/></section>
        {report?<section className="report-card"><div className="section-heading"><div><div className="eyebrow">REPOSITORY INTELLIGENCE</div><h2>{report.full_name}</h2><p>{report.description||'No repository description provided.'}</p></div><a className="outline-btn" href={`https://github.com/${report.full_name}`} target="_blank" rel="noreferrer">Open on GitHub <ExternalLink size={14}/></a></div><div className="repo-facts"><span><GitBranch size={14}/>{report.default_branch}</span><span><Github size={14}/>{report.stars.toLocaleString()} stars</span><span><Code2 size={14}/>{report.language||'Language not detected'}</span><span><Check size={14}/>{report.files_scanned} files scanned</span></div><div className="report-columns"><div><h3>Findings <span>{report.findings.length}</span></h3>{report.findings.length===0?<div className="empty-findings"><ShieldCheck size={24}/><b>No basic scan findings</b><p>This limited static scan did not detect TODO/FIXME markers or credential-like assignments in the inspected files. It is not a full security audit.</p></div>:<div className="finding-list">{report.findings.map((f,i)=><div className="finding" key={`${f.file}-${f.line}-${i}`}><div className={`finding-icon ${f.severity}`}><AlertTriangle size={15}/></div><div><b>{f.title}</b><p>{f.detail}</p><small>{f.file}{f.line?` · line ${f.line}`:''}</small></div><span className={`severity ${f.severity}`}>{f.severity}</span></div>)}</div>}</div><div className="language-panel"><h3>Language breakdown</h3>{Object.entries(report.languages).sort((a,b)=>b[1]-a[1]).slice(0,6).map(([lang,bytes])=><div className="language-row" key={lang}><div><span>{lang}</span><small>{formatBytes(bytes)}</small></div><div className="language-track"><i style={{width:`${Math.max(3,bytes/Math.max(1,...Object.values(report.languages))*100)}%`}}/></div></div>)}</div></div><div className="disclaimer"><Info size={14}/> Basic static inspection only — not an AI review or complete vulnerability assessment.</div></section>:<section className="lower-grid"><div className="panel activity-panel"><div className="panel-heading"><div><h2>Recent activity</h2><p>Your engineering timeline will appear here.</p></div><span className="live-label"><i/> READY</span></div><div className="empty-state"><div className="empty-icon"><Activity size={22}/></div><b>Your workspace is ready</b><p>Connect a repository above to start your first inspection.</p></div></div><div className="panel roadmap-panel"><div className="panel-heading"><div><h2>DevPilot toolkit</h2><p>Available now and on the roadmap</p></div><Sparkles size={17} className="purple"/></div><Roadmap icon={<Check size={15}/>} title="Repository inspection" detail="Public repositories · Static scan" status="LIVE"/><Roadmap icon={<Bot size={15}/>} title="AI code explanations" detail="Gemini BYOK" status="LIVE"/><Roadmap icon={<GitBranch size={15}/>} title="PR review & fix proposals" detail="BYOK · human-approved writes" status="LIVE"/><Roadmap icon={<Terminal size={15}/>} title="Isolated test runner" detail="Sandbox execution" status="PLANNED"/></div></section>}
        <footer className="footer"><span>© 2026 DevPilot AI</span><span>Built for developers, with <b>careful AI.</b></span><span>v0.5.0 · PR automation</span></footer>
      </div>
    </main>
  </div>
}
function Metric({icon,label,value,note,tone=''}:{icon:ReactNode;label:string;value:string;note:string;tone?:string}){return <div className="metric-card"><div className="metric-top"><span>{label}</span><div>{icon}</div></div><strong className={tone}>{value}</strong><small>{note}</small></div>}
function Roadmap({icon,title,detail,status}:{icon:ReactNode;title:string;detail:string;status:string}){return <div className="roadmap-item"><div className={`roadmap-icon ${status==='LIVE'?'done':''}`}>{icon}</div><div><b>{title}</b><small>{detail}</small></div><span className={`mini-status ${status==='LIVE'?'available':'planned'}`}>{status}</span></div>}
function formatBytes(bytes:number){return bytes>1024*1024?`${(bytes/1024/1024).toFixed(1)} MB`:`${(bytes/1024).toFixed(1)} KB`}
