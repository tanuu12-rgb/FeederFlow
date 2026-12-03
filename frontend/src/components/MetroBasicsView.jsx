import React, { useEffect, useState } from 'react'

export default function MetroBasicsView({ onOpenCommuter }) {
  const [info, setInfo] = useState(null)
  const [origin, setOrigin] = useState('Vanaz')
  const [destination, setDestination] = useState('Swargate')
  const [fareResult, setFareResult] = useState(null)

  useEffect(() => {
    fetch('/api/metro/info')
      .then((r) => r.json())
      .then((data) => setInfo(data))
  }, [])

  useEffect(() => {
    if (!origin || !destination) return
    fetch(
      `/api/metro/fare?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}`,
    )
      .then((r) => r.json())
      .then((data) => setFareResult(data))
  }, [origin, destination])

  const allStations = Array.from(
    new Set((info?.lines || []).flatMap((l) => l.stations.map((s) => s.name))),
  )

  return (
    <div>
      <div className="disclaimer-banner">
        <strong>Estimated Metro Info (No Real-Time Claims):</strong> Train frequencies and fare
        slabs are static placeholder estimates from <code>assumptions.json</code>, not live Maha
        Metro feeds.
      </div>

      {/* Estimated Next Train by Frequency Band */}
      <div className="grid-2">
        {(info?.lines || []).map((line) => (
          <div className="card" key={line.line_name}>
            <div className="card-header">
              <h3 className="card-title">{line.line_name}</h3>
              <span className="badge-sim">Estimated</span>
            </div>
            <div className="stat-value">
              Peak: every {line.peak_headway_min} min (Est.)
            </div>
            <div className="stat-label">
              Off-peak: every {line.offpeak_headway_min} min (Est.) • {line.stations.length}{' '}
              stations
            </div>
          </div>
        ))}
      </div>

      {/* Fare Calculator */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Metro Fare Calculator (Estimated)</h3>
          <span className="badge-sim">Estimated fare table</span>
        </div>
        <div className="controls-bar">
          <div className="control-group">
            <label>
              <span>Origin Station</span>
            </label>
            <select value={origin} onChange={(e) => setOrigin(e.target.value)}>
              {allStations.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>
          <div className="control-group">
            <label>
              <span>Destination Station</span>
            </label>
            <select value={destination} onChange={(e) => setDestination(e.target.value)}>
              {allStations.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>
          <div className="control-group">
            <label>
              <span>Estimated Fare</span>
            </label>
            <div className="stat-value">
              {fareResult ? `₹${fareResult.estimated_fare_inr}` : '—'}
            </div>
            <div className="stat-label">
              {fareResult ? `${fareResult.station_hops} station hops (interchange via Civil Court)` : ''}
            </div>
          </div>
        </div>
      </div>

      {/* Station Lists with Link to Commuter Options */}
      <div className="grid-2">
        {(info?.lines || []).map((line) => (
          <div className="card" key={line.line_name}>
            <div className="card-header">
              <h3 className="card-title">{line.line_name} Stations</h3>
              <span className="badge-sim">Estimated</span>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Station</th>
                    <th>Last-Mile Options</th>
                  </tr>
                </thead>
                <tbody>
                  {line.stations.map((st) => (
                    <tr key={`${line.line_name}-${st.name}`}>
                      <td>
                        <strong>{st.name}</strong>
                      </td>
                      <td>
                        {st.has_feeder_model ? (
                          <button
                            className="btn btn-primary"
                            style={{ padding: '0.3rem 0.7rem', fontSize: '0.8rem' }}
                            onClick={() => onOpenCommuter(st.feeder_station_id)}
                          >
                            View last-mile options →
                          </button>
                        ) : (
                          <span className="stat-label">Feeder model not built</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

