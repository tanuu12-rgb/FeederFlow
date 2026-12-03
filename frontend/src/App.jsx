import React, { useEffect, useState } from 'react'
import OperatorDashboard from './components/OperatorDashboard.jsx'
import CommuterView from './components/CommuterView.jsx'
import MetroBasicsView from './components/MetroBasicsView.jsx'

export default function App() {
  const [view, setView] = useState('landing') // 'landing' | 'operator' | 'commuter' | 'metro'
  const [scenarioStarted, setScenarioStarted] = useState(false)
  const [commuterStationId, setCommuterStationId] = useState('vanaz')
  const [meta, setMeta] = useState(null)

  useEffect(() => {
    fetch('/api/meta')
      .then((r) => r.json())
      .then((data) => setMeta(data))
      .catch(() => {})
  }, [])

  const runScenario = () => {
    setScenarioStarted(true)
    setView('operator')
  }

  return (
    <div>
      <header className="topbar">
        <div className="brand" onClick={() => setView('landing')}>
          <span>FeederFlow Pune</span>
          <span className="badge-sim">Simulated data</span>
        </div>
        <nav className="nav-pills">
          <button
            className={`nav-btn ${view === 'landing' ? 'active' : ''}`}
            onClick={() => setView('landing')}
          >
            Home
          </button>
          <button
            className={`nav-btn ${view === 'operator' ? 'active' : ''}`}
            onClick={() => setView('operator')}
          >
            Operator view
          </button>
          <button
            className={`nav-btn ${view === 'commuter' ? 'active' : ''}`}
            onClick={() => setView('commuter')}
          >
            Commuter view
          </button>
          <button
            className={`nav-btn ${view === 'metro' ? 'active' : ''}`}
            onClick={() => setView('metro')}
          >
            Metro basics
          </button>
        </nav>
      </header>

      <main className="container">
        {view === 'landing' && (
          <section className="hero">
            <span className="badge-sim" style={{ marginBottom: '0.75rem' }}>
              Prototype • Simulated &amp; Assumption-Based Data Only
            </span>
            <h1>Pune Metro Last-Mile Feeder &amp; Pooled Pickup Planner</h1>
            <p>
              Estimate unserved last-mile demand around Pune Metro stations, allocate a limited
              feeder bus fleet across time bands, and group commuters into scheduled pooled pickups.
            </p>
            <div className="hero-actions">
              <button className="btn btn-primary" onClick={() => setView('operator')}>
                Operator view
              </button>
              <button className="btn btn-secondary" onClick={() => setView('commuter')}>
                Commuter view
              </button>
              <button className="btn btn-accent" onClick={runScenario}>
                Run simulated scenario
              </button>
            </div>
          </section>
        )}

        {view === 'operator' && (
          <OperatorDashboard meta={meta} initialScenario={scenarioStarted} />
        )}

        {view === 'commuter' && (
          <CommuterView meta={meta} initialStationId={commuterStationId} />
        )}

        {view === 'metro' && (
          <MetroBasicsView
            onOpenCommuter={(stId) => {
              setCommuterStationId(stId)
              setView('commuter')
            }}
          />
        )}
      </main>
    </div>
  )
}

