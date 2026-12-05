import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowDownToLine, ArrowRight, BarChart3, Check, ChevronRight, CircleAlert, CircleCheck,
  ClipboardList, FileSearch, FileText, Lightbulb, LoaderCircle, Moon, ScanLine, ShieldCheck,
  Sun, Target, UploadCloud, X,
} from 'lucide-react'
import { fileError, MAX_DESCRIPTION, requestAnalysis } from './api'
import './style.css'

function App() {
  const [theme, setTheme] = useState(() =>
    localStorage.getItem('resume-theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
  )
  const [file, setFile] = useState(null)
  const [description, setDescription] = useState('')
  const [dragging, setDragging] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [reportError, setReportError] = useState('')
  const [busy, setBusy] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const input = useRef(null)
  const results = useRef(null)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('resume-theme', theme)
  }, [theme])

  function selectFile(candidate) {
    if (!candidate || busy) return
    const message = fileError(candidate)
    setError(message)
    if (!message) setFile(candidate)
  }

  async function submit(event) {
    event.preventDefault()
    if (!file || busy) {
      if (!file) setError('Upload a résumé to start your analysis.')
      return
    }
    setBusy(true)
    setError('')
    setReportError('')
    setResult(null)
    try {
      const data = await requestAnalysis('/api/analyze', file, description, AbortSignal.timeout(60_000))
      setResult({ data, file, description })
      requestAnimationFrame(() => {
        results.current?.focus({ preventScroll: true })
        results.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      })
    } catch (problem) {
      setError(problem.name === 'TimeoutError' ? 'Analysis timed out. Try a smaller document.' : problem.message)
    } finally {
      setBusy(false)
    }
  }

  async function download() {
    if (!result || downloading) return
    setDownloading(true)
    setReportError('')
    try {
      const blob = await requestAnalysis('/api/report', result.file, result.description, AbortSignal.timeout(60_000))
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = 'resume-analysis.pdf'
      anchor.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (problem) {
      setReportError(problem.name === 'TimeoutError' ? 'Report generation timed out. Try again.' : problem.message)
    } finally {
      setDownloading(false)
    }
  }

  const changed = result && (result.file !== file || result.description !== description)
  return (
    <div className="min-h-screen">
      <header className="topbar">
        <div className="shell flex h-full items-center justify-between gap-4">
          <a className="brand" href="./" aria-label="Resume Analyzer home">
            <span className="brand-icon"><ScanLine size={21} /></span>
            <span>Resume<span className="brand-accent">Analyzer</span></span>
          </a>
          <button type="button" className="icon-button" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}>
            {theme === 'dark' ? <Sun size={19} /> : <Moon size={18} />}
          </button>
        </div>
      </header>

      <main className="shell main-grid">
        <div className="intro">
          <h1>Resume analysis</h1>
          <p>Check ATS compatibility, see how your résumé matches a job, and find specific ways to improve it.</p>
        </div>

        <div className="workspace">
          <form className="card input-card" onSubmit={submit}>
            <div className="card-heading">
              <div className="section-icon"><FileText size={19} /></div>
              <h2>New analysis</h2>
            </div>
            <div className="form-field">
              <label htmlFor="resume-file">Résumé</label>
              <input id="resume-file" className="sr-only" ref={input} type="file" accept=".pdf,.docx"
                disabled={busy} onChange={(event) => { selectFile(event.target.files[0]); event.target.value = '' }} />
              <div className={'dropzone' + (dragging ? ' dragging' : '') + (file ? ' selected-file' : '')}
                onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
                onDragLeave={() => setDragging(false)}
                onDrop={(event) => { event.preventDefault(); setDragging(false); selectFile(event.dataTransfer.files[0]) }}>
                {file ? (
                  <>
                    <span className="section-icon"><FileText size={20} /></span>
                    <div className="min-w-0 flex-1"><p className="file-name">{file.name}</p><p className="muted small">{(file.size / 1024).toFixed(1)} KB</p></div>
                    <button type="button" className="icon-button" aria-label="Remove résumé" disabled={busy}
                      onClick={() => { setFile(null); setError('') }}><X size={16} /></button>
                  </>
                ) : (
                  <button type="button" className="drop-button" disabled={busy} onClick={() => input.current?.click()}>
                    <span className="upload-icon"><UploadCloud size={24} /></span>
                    <span><strong>Choose a file</strong> or drag it here</span>
                    <span className="muted small">PDF or DOCX · Up to 5 MB</span>
                  </button>
                )}
              </div>
            </div>
            <div className="form-field">
              <div className="flex items-center justify-between gap-2">
                <label htmlFor="description">Job description</label><span className="muted small">Optional</span>
              </div>
              <textarea id="description" value={description} disabled={busy} maxLength={MAX_DESCRIPTION}
                onChange={(event) => setDescription(event.target.value)}
                placeholder="Paste a job description to see matched skills and gaps." />
              <p className="counter">{description.length.toLocaleString()} / {MAX_DESCRIPTION.toLocaleString()}</p>
            </div>
            {error && <p className="error" role="alert"><CircleAlert size={17} />{error}</p>}
            <button className="primary-button w-full" disabled={busy} type="submit">
              {busy ? <><LoaderCircle className="animate-spin" size={17} /> Analyzing…</> : <>Analyze résumé <ArrowRight size={17} /></>}
            </button>
            <p className="privacy"><ShieldCheck size={15} /> Files are processed for the request and aren’t saved by the app.</p>
          </form>

          <section className="card preview-card" aria-labelledby="preview-heading">
            <div className="card-heading">
              <div className="section-icon"><BarChart3 size={19} /></div>
              <h2 id="preview-heading">Analysis overview</h2>
            </div>
            {result ? (
              <div className="summary" aria-live="polite">
                <div className="score-pair">
                  <Score label="ATS compatibility" value={result.data.ats_score} />
                  {result.data.job && <Score label="Job match" value={result.data.job.score} />}
                </div>
                <p className="muted small">{result.data.document.format} · {result.data.document.words.toLocaleString()} words
                  {result.data.document.pages ? ' · ' + result.data.document.pages + ' pages' : ''}</p>
                {changed && <p className="muted small">These results are from your previous analysis.</p>}
                <button className="secondary-button" onClick={download} disabled={downloading}>
                  {downloading ? <LoaderCircle className="animate-spin" size={17} /> : <ArrowDownToLine size={17} />}
                  {downloading ? 'Preparing report…' : 'Download PDF report'}
                </button>
                {reportError && <p className="error" role="alert"><CircleAlert size={17} />{reportError}</p>}
              </div>
            ) : (
              <div className="preview-content">
                <div className="preview-mark"><FileSearch size={28} strokeWidth={1.5} /></div>
                <p className="empty-heading">Your results will appear here</p>
                <p className="muted">Upload a résumé to get started.</p>
                <div className="preview-list">
                  <PreviewItem icon={ClipboardList} title="ATS compatibility" detail="Check headings, contact details, and text readability." />
                  <PreviewItem icon={Target} title="Job match and skill gaps" detail="See which skills from a job description appear in your résumé." />
                  <PreviewItem icon={Lightbulb} title="Improvement recommendations" detail="Get prioritized changes and download a PDF report." />
                </div>
              </div>
            )}
          </section>
        </div>

        {result && <Results data={result.data} reference={results} />}
        <footer className="footer"><span>Resume Analyzer</span><a href="/api/docs">API documentation <ChevronRight size={14} /></a></footer>
      </main>
    </div>
  )
}

function PreviewItem({ icon: Icon, title, detail }) {
  return <div className="preview-item"><span className="mini-icon"><Icon size={17} /></span><div><h3>{title}</h3><p>{detail}</p></div></div>
}

function Score({ label, value }) {
  return <div className="score"><div className="score-ring" style={{ '--score': value + '%' }}>
    <strong>{value}<small>/100</small></strong></div><span>{label}</span></div>
}

function Results({ data, reference }) {
  return (
    <section className="results-grid" ref={reference} tabIndex={-1} aria-label="Analysis results">
      <article className="card detail-card">
        <div className="card-heading"><div className="section-icon"><ClipboardList size={19} /></div><h2>ATS score breakdown</h2></div>
        {data.checks.map((check) => <div className="check-row" key={check.name}>
          <div className="flex justify-between gap-3"><h3>{check.name}</h3><span>{check.points}/{check.maximum}</span></div>
          <meter value={check.points} max={check.maximum} aria-label={check.name}>{check.points}/{check.maximum}</meter>
          <p className="muted small">{check.detail}</p>
        </div>)}
        <p className="muted small mt-4">Scores estimate compatibility from extracted text. Employer screening rules vary.</p>
      </article>
      <article className="card detail-card">
        <div className="card-heading"><div className="section-icon"><Target size={19} /></div><h2>Skills and job match</h2></div>
        {data.job ? <>
          <div className="metrics"><p><strong>{data.job.skill_coverage === null ? '—' : data.job.skill_coverage + '%'}</strong>Skill coverage</p>
            <p><strong>{data.job.language_overlap}%</strong>Language overlap</p></div>
          <h3 className="skill-heading">Matched skills</h3>
          <div className="chips">{data.job.matched_skills.length ? data.job.matched_skills.map((skill) => <span className="chip match" key={skill}><Check size={13} />{skill}</span>) : <p className="muted small">No recognized job skills matched.</p>}</div>
          <h3 className="skill-heading">Skill gaps</h3>
          <div className="chips">{data.job.gaps.length ? data.job.gaps.map(({skill, importance}) => <span className="chip gap" key={skill}>{skill}<small>{importance}</small></span>)
            : <p className="muted small">{data.job.skill_coverage === null ? 'No catalogued skills found in the job description.' : 'All recognized job skills were found.'}</p>}</div>
        </> : <p className="muted small">Add a job description and analyze again to compare skills.</p>}
        <h3 className="skill-heading">Skills detected in your résumé</h3>
        <div className="chips">{data.skills.length ? data.skills.map((skill) => <span className="chip" key={skill}>{skill}</span>) : <p className="muted small">No catalogued skills found.</p>}</div>
      </article>
      <article className="card detail-card recommendation-card">
        <div className="card-heading"><div className="section-icon"><Lightbulb size={19} /></div><h2>Recommended improvements</h2></div>
        <ul>{data.recommendations.map((item) => <li key={item.title}>
          <CircleCheck size={17} className="recommendation-icon" />
          <div><h3>{item.title}</h3><p className="muted">{item.detail}</p></div>
          <span className={'priority ' + item.priority.toLowerCase()}>{item.priority}</span>
        </li>)}</ul>
      </article>
    </section>
  )
}

createRoot(document.getElementById('root')).render(<App />)

