import { useState, useEffect, useCallback } from 'react'
import { 
  saveJobDescription, 
  uploadResumes, 
  getDashboardStats, 
  getCandidates, 
  getCandidateDetails, 
  clearResults 
} from './services/api'
import './index.css'

const SAMPLE_JDS = [
  {
    title: "Cloud & DevOps Engineer",
    text: "We are seeking a Cloud & DevOps Engineer to join our infrastructure team. Required skills: Python, React, AWS, Docker, Kubernetes, SQL, CI/CD, Git. The ideal candidate should have experience containerizing microservices, automating deployment pipelines, and managing relational databases."
  },
  {
    title: "Data Scientist / ML Engineer",
    text: "Looking for an experienced Data Scientist with strong Python, SQL, Machine Learning, Deep Learning, Scikit-learn, Pandas, NumPy, NLP, and Data Visualization skills. Candidate should have a degree in Computer Science or Statistics and practical experience developing ML models."
  }
]

function App() {
  const [jobDescription, setJobDescription] = useState('')
  const [jobId, setJobId] = useState(null)
  const [extractedJdSkills, setExtractedJdSkills] = useState([])
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(false)
  const [stats, setStats] = useState(null)
  const [candidates, setCandidates] = useState([])
  const [selectedCandidate, setSelectedCandidate] = useState(null)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [alertInfo, setAlertInfo] = useState(null)
  
  // Search, filter, and sorting state
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [sortBy, setSortBy] = useState('SCORE_DESC')

  const refreshData = useCallback(async () => {
    try {
      const statsData = await getDashboardStats()
      setStats(statsData)
      const candsData = await getCandidates()
      setCandidates(candsData)
    } catch (err) {
      console.error("Error refreshing dashboard data:", err)
    }
  }, [])

  useEffect(() => {
    let isMounted = true
    const init = async () => {
      try {
        const statsData = await getDashboardStats()
        if (isMounted) setStats(statsData)
        const candsData = await getCandidates()
        if (isMounted) setCandidates(candsData)
      } catch (err) {
        console.error("Error initializing dashboard data:", err)
      }
    }
    init()
    return () => { isMounted = false }
  }, [])

  const showAlert = (message, type = 'info') => {
    setAlertInfo({ message, type })
    setTimeout(() => {
      setAlertInfo(null)
    }, 6000)
  }

  const handleSaveJob = async () => {
    if (!jobDescription.trim()) {
      return showAlert("Please enter a valid Job Description.", "error")
    }
    setLoading(true)
    try {
      const res = await saveJobDescription(jobDescription)
      setJobId(res.job_id)
      setExtractedJdSkills(res.extracted_skills || [])
      showAlert(`Job Description saved successfully! Extracted ${res.extracted_skills?.length || 0} required skills.`, "success")
    } catch (err) {
      showAlert(`Error saving JD: ${err.message}`, "error")
    } finally {
      setLoading(false)
    }
  }

  const handleFileChange = (e) => {
    const selected = Array.from(e.target.files)
    setFiles(prev => [...prev, ...selected])
  }

  const handleRemoveFile = (indexToRemove) => {
    setFiles(prev => prev.filter((_, idx) => idx !== indexToRemove))
  }

  const handleAnalyze = async () => {
    if (!jobId) {
      return showAlert("Please save the Job Description first (Step 1).", "error")
    }
    if (files.length === 0) {
      return showAlert("Please select at least one resume file (.pdf or .docx).", "error")
    }
    
    setLoading(true)
    try {
      const response = await uploadResumes(jobId, files)
      if (response.failed_files && response.failed_files.length > 0) {
        const failedMsg = response.failed_files.map(f => `${f.filename}: ${f.reason}`).join(", ")
        showAlert(`Screening completed with warnings: ${failedMsg}`, "error")
      } else {
        showAlert(`Screening completed successfully! Processed ${response.processed_count} candidate(s).`, "success")
      }
      setFiles([])
      await refreshData()
    } catch (err) {
      showAlert(`Screening failed: ${err.message}`, "error")
    } finally {
      setLoading(false)
    }
  }

  const handleViewDetails = async (id) => {
    try {
      const data = await getCandidateDetails(id)
      setSelectedCandidate(data)
      setIsModalOpen(true)
    } catch (err) {
      showAlert(`Error fetching candidate details: ${err.message}`, "error")
    }
  }

  const handleClear = async () => {
    if (window.confirm("Are you sure you want to clear all candidate records, jobs, and temporary uploads?")) {
      try {
        await clearResults()
        setJobDescription('')
        setJobId(null)
        setExtractedJdSkills([])
        setFiles([])
        await refreshData()
        showAlert("All data cleared successfully.", "info")
      } catch (err) {
        showAlert(`Error clearing data: ${err.message}`, "error")
      }
    }
  }

  // Filtered & Sorted Candidates
  const filteredCandidates = candidates.filter(cand => {
    const matchesSearch = cand.name.toLowerCase().includes(searchTerm.toLowerCase()) || 
                          (cand.email && cand.email.toLowerCase().includes(searchTerm.toLowerCase()))
    const matchesFilter = statusFilter === 'ALL' || cand.status === statusFilter
    return matchesSearch && matchesFilter
  }).sort((a, b) => {
    if (sortBy === 'SCORE_DESC') return b.score - a.score
    if (sortBy === 'SCORE_ASC') return a.score - b.score
    if (sortBy === 'NAME_AZ') return a.name.localeCompare(b.name)
    return 0
  })

  return (
    <div className="dashboard-container">
      {/* Header */}
      <div className="header">
        <span className="header-badge">Final Year Project Evaluation Review</span>
        <h1>AI-Powered Resume Screening System</h1>
        <p>Decoupled Semantic Vector Similarity, Deterministic Skill Matching & Explainable Candidate Insights</p>
      </div>

      {/* Global Alert Notification */}
      {alertInfo && (
        <div className={`alert-banner alert-${alertInfo.type}`}>
          <span>{alertInfo.message}</span>
          <button className="remove-file-btn" onClick={() => setAlertInfo(null)}>&times;</button>
        </div>
      )}

      {/* STEP 1: Job Description Setup */}
      <div className="card">
        <div className="card-title-row">
          <h2>
            <span>1.</span> Job Description Specification
          </h2>
          <button className="btn btn-danger btn-sm" onClick={handleClear} title="Reset system data">
            Clear All Data
          </button>
        </div>

        <div className="sample-buttons">
          <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', alignSelf: 'center', fontWeight: 600 }}>
            Quick Load Sample JD:
          </span>
          {SAMPLE_JDS.map((sample, idx) => (
            <button
              key={idx}
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setJobDescription(sample.text)}
            >
              {sample.title}
            </button>
          ))}
        </div>

        <textarea 
          placeholder="Paste or enter job description requirements here (e.g., Looking for a Senior Cloud Engineer with Python, React, AWS, Docker, Kubernetes, SQL)..."
          value={jobDescription}
          onChange={(e) => setJobDescription(e.target.value)}
        />

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <button 
            className="btn" 
            onClick={handleSaveJob} 
            disabled={loading || !jobDescription.trim()}
          >
            {jobId ? 'Update Job Description' : 'Save & Parse Job Description'}
          </button>
          {jobId && (
            <span style={{ fontSize: '0.9rem', color: 'var(--status-shortlisted)', fontWeight: 600 }}>
              ✓ Job ID #{jobId} Active
            </span>
          )}
        </div>

        {extractedJdSkills.length > 0 && (
          <div style={{ marginTop: '1.25rem' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
              Extracted Required Skills ({extractedJdSkills.length}):
            </span>
            <div className="skills-container" style={{ marginTop: '0.35rem' }}>
              {extractedJdSkills.map((s, idx) => (
                <span key={idx} className="skill-tag">{s}</span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* STEP 2: Resume Upload Section */}
      <div className="card">
        <div className="card-title-row">
          <h2>
            <span>2.</span> Upload Resumes (PDF / DOCX)
          </h2>
          <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Max 10MB per document
          </span>
        </div>

        <div 
          className="file-dropzone" 
          onClick={() => document.getElementById('fileUpload').click()}
        >
          <div className="dropzone-icon">📁</div>
          <p style={{ fontWeight: 600, fontSize: '1rem', color: 'var(--text-main)' }}>
            Click here to select candidate resumes (.pdf, .docx)
          </p>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
            Supports single or batch multi-file uploads
          </p>
          <input 
            type="file" 
            id="fileUpload" 
            multiple 
            accept=".pdf,.docx" 
            style={{ display: 'none' }} 
            onChange={handleFileChange}
          />
        </div>

        {/* Selected files preview */}
        {files.length > 0 && (
          <div className="file-list-preview">
            {files.map((file, idx) => (
              <div key={idx} className="file-list-item">
                <span>📄 <strong>{file.name}</strong> ({(file.size / 1024).toFixed(1)} KB)</span>
                <button 
                  className="remove-file-btn" 
                  onClick={() => handleRemoveFile(idx)}
                  title="Remove file"
                >
                  &times;
                </button>
              </div>
            ))}
          </div>
        )}

        <div style={{ marginTop: '1.25rem' }}>
          <button 
            className="btn" 
            onClick={handleAnalyze}
            disabled={loading || files.length === 0 || !jobId}
          >
            {loading ? 'Executing NLP & Semantic Matching Pipeline...' : `Screen & Rank Resumes (${files.length} selected)`}
          </button>
        </div>

        {loading && (
          <div className="loader-wrapper">
            <div className="spinner"></div>
            <span>Evaluating semantic embeddings & ATS completeness...</span>
          </div>
        )}
      </div>

      {/* STEP 3: Summary Analytics Dashboard */}
      {stats && stats.total_resumes > 0 && (
        <>
          <div className="stats-grid">
            <div className="stat-card">
              <h3>Total Candidates</h3>
              <div className="value">{stats.total_resumes}</div>
            </div>
            <div className="stat-card">
              <h3>Shortlisted</h3>
              <div className="value" style={{ color: 'var(--status-shortlisted)' }}>
                {stats.shortlisted}
              </div>
            </div>
            <div className="stat-card">
              <h3>Under Review</h3>
              <div className="value" style={{ color: 'var(--status-review)' }}>
                {stats.under_review}
              </div>
            </div>
            <div className="stat-card">
              <h3>Average Match</h3>
              <div className="value">{stats.avg_match_score}%</div>
            </div>
          </div>

          {/* STEP 4: Candidate Ranking & Filtering Table */}
          <div className="card">
            <div className="table-toolbar">
              <h2>Candidate Screening Rankings</h2>

              {/* Filter pills */}
              <div className="filter-group">
                {['ALL', 'SHORTLISTED', 'UNDER REVIEW', 'NOT SHORTLISTED'].map((st) => (
                  <button
                    key={st}
                    className={`filter-btn ${statusFilter === st ? 'active' : ''}`}
                    onClick={() => setStatusFilter(st)}
                  >
                    {st === 'ALL' ? 'All Candidates' : st}
                  </button>
                ))}
              </div>

              {/* Search & Sort */}
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <input
                  type="text"
                  className="search-input"
                  placeholder="Search by candidate name..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
                <select 
                  className="search-input" 
                  style={{ minWidth: '150px' }}
                  value={sortBy} 
                  onChange={(e) => setSortBy(e.target.value)}
                >
                  <option value="SCORE_DESC">Score: High to Low</option>
                  <option value="SCORE_ASC">Score: Low to High</option>
                  <option value="NAME_AZ">Name: A-Z</option>
                </select>
              </div>
            </div>

            {filteredCandidates.length === 0 ? (
              <p style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '2rem' }}>
                No candidate records match the current filter or search criteria.
              </p>
            ) : (
              <div className="table-responsive">
                <table>
                  <thead>
                    <tr>
                      <th style={{ width: '60px' }}>Rank</th>
                      <th>Candidate Name</th>
                      <th>Overall Match</th>
                      <th>Status</th>
                      <th>Component Scores</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredCandidates.map((cand, index) => (
                      <tr key={cand.id}>
                        <td>
                          <span className={`rank-badge ${index === 0 ? 'top-1' : ''}`}>
                            #{index + 1}
                          </span>
                        </td>
                        <td>
                          <strong>{cand.name}</strong>
                          {cand.email && (
                            <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                              {cand.email}
                            </div>
                          )}
                        </td>
                        <td>
                          <span style={{ fontSize: '1.15rem', fontWeight: 800 }}>
                            {cand.score}%
                          </span>
                        </td>
                        <td>
                          <span className={`status-badge status-${cand.status.replace(/\s+/g, '-')}`}>
                            {cand.status}
                          </span>
                        </td>
                        <td>
                          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'flex', gap: '0.75rem' }}>
                            <span>Semantic: <strong>{cand.similarity_score}%</strong></span>
                            <span>Skill: <strong>{cand.skill_match_score}%</strong></span>
                            <span>ATS: <strong>{cand.ats_score}</strong></span>
                          </div>
                        </td>
                        <td>
                          <button 
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleViewDetails(cand.id)}
                          >
                            View Analysis
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}

      {/* STEP 5: Explainable AI (XAI) Candidate Detail Modal */}
      {isModalOpen && selectedCandidate && (
        <div className="modal-overlay" onClick={() => setIsModalOpen(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <button className="close-btn" onClick={() => setIsModalOpen(false)}>&times;</button>
            
            <div className="modal-header">
              <div>
                <h2>{selectedCandidate.name}</h2>
                <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: '0.2rem' }}>
                  Document: {selectedCandidate.resume_filename}
                </p>
              </div>
              <span className={`status-badge status-${selectedCandidate.status.replace(/\s+/g, '-')}`}>
                {selectedCandidate.status}
              </span>
            </div>
            
            {/* Explainable Decision Rationale Box */}
            <div className={`explanation-card ${selectedCandidate.status.replace(/\s+/g, '-')}`}>
              <h4>Explainable AI (XAI) Screening Rationale</h4>
              <p style={{ fontSize: '0.95rem', lineHeight: '1.6' }}>
                {selectedCandidate.explanation}
              </p>
            </div>

            {/* 4 Score Metrics */}
            <div className="detail-metrics-grid">
              <div className="metric-box">
                <div className="metric-label">Final Weighted Score</div>
                <div className="metric-num" style={{ color: 'var(--primary)' }}>
                  {selectedCandidate.overall_score}%
                </div>
              </div>
              <div className="metric-box">
                <div className="metric-label">Semantic Similarity (60%)</div>
                <div className="metric-num">
                  {selectedCandidate.jd_similarity}%
                </div>
              </div>
              <div className="metric-box">
                <div className="metric-label">Skill Match (30%)</div>
                <div className="metric-num">
                  {selectedCandidate.skill_match}%
                </div>
              </div>
              <div className="metric-box">
                <div className="metric-label">ATS Score (10%)</div>
                <div className="metric-num" style={{ color: 'var(--status-shortlisted)' }}>
                  {selectedCandidate.ats_score}/100
                </div>
              </div>
            </div>

            {/* Contact Details */}
            <div className="contact-bar">
              <div>
                <strong>Email:</strong> {selectedCandidate.email || 'Not Extracted'}
              </div>
              <div>
                <strong>Phone:</strong> {selectedCandidate.phone || 'Not Extracted'}
              </div>
            </div>

            {/* Skills Breakdown */}
            <div className="detail-section">
              <h4>Matched Skills ({selectedCandidate.matched_skills.length})</h4>
              <div className="skills-container">
                {selectedCandidate.matched_skills.length > 0 ? (
                  selectedCandidate.matched_skills.map((s, i) => (
                    <span key={i} className="skill-tag">✓ {s}</span>
                  ))
                ) : (
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>None</span>
                )}
              </div>
            </div>

            <div className="detail-section">
              <h4>Missing Required Skills ({selectedCandidate.missing_skills.length})</h4>
              <div className="skills-container">
                {selectedCandidate.missing_skills.length > 0 ? (
                  selectedCandidate.missing_skills.map((s, i) => (
                    <span key={i} className="skill-tag missing">✗ {s}</span>
                  ))
                ) : (
                  <span style={{ color: 'var(--status-shortlisted)', fontSize: '0.9rem', fontWeight: 600 }}>
                    ✓ All required skills matched!
                  </span>
                )}
              </div>
            </div>
            
            {/* Learning & Career Recommendations */}
            <div className="detail-section">
              <h4>Candidate Career & Learning Recommendations</h4>
              <ul className="recommendations-list">
                {selectedCandidate.recommended_skills.map((rec, i) => (
                  <li key={i}>{rec}</li>
                ))}
              </ul>
            </div>
            
            {/* Certifications (if detected) */}
            {selectedCandidate.certifications && selectedCandidate.certifications.length > 0 && (
              <div className="detail-section">
                <h4>Extracted Certifications</h4>
                <div className="skills-container">
                  {selectedCandidate.certifications.map((c, i) => (
                    <span key={i} className="skill-tag" style={{ background: '#fef3c7', color: '#92400e' }}>
                      🎖️ {c}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Extracted Experience */}
            <div className="detail-section">
              <h4>Extracted Experience Highlights</h4>
              <div className="scroll-box">
                {selectedCandidate.experience && selectedCandidate.experience.length > 0 ? (
                  <ul style={{ paddingLeft: '1.25rem' }}>
                    {selectedCandidate.experience.map((exp, i) => <li key={i}>{exp}</li>)}
                  </ul>
                ) : (
                  <span style={{ color: 'var(--text-muted)' }}>No standard experience section detected.</span>
                )}
              </div>
            </div>

            {/* Raw Extracted Resume Text */}
            <div className="detail-section">
              <h4>Raw Parsed Text (First 1,000 Characters)</h4>
              <div className="scroll-box" style={{ whiteSpace: 'pre-wrap', fontFamily: 'monospace', fontSize: '0.8rem' }}>
                {selectedCandidate.resume_text ? selectedCandidate.resume_text.slice(0, 1000) + "..." : "No text available"}
              </div>
            </div>

          </div>
        </div>
      )}
    </div>
  )
}

export default App
