import React, { useEffect, useState } from 'react'

export default function CommuterView({ meta, initialStationId = 'vanaz' }) {
  const [stationId, setStationId] = useState(initialStationId)
  const [pickupId, setPickupId] = useState('')
  const [departureTime, setDepartureTime] = useState('08:35')
  const [optionsData, setOptionsData] = useState(null)
  const [registration, setRegistration] = useState(null)

  useEffect(() => {
    setStationId(initialStationId)
    setPickupId('')
    setRegistration(null)
  }, [initialStationId])

  useEffect(() => {
    let cancelled = false
    const params = new URLSearchParams({ station_id: stationId })
    if (pickupId) params.set('pickup_id', pickupId)
    fetch(`/api/commuter/options?${params}`)
      .then((r) => r.json())
      .then((data) => {
        if (!cancelled) {
          setOptionsData(data)
          if (!pickupId && data.selected_pickup?.pickup_id) {
            setPickupId(data.selected_pickup.pickup_id)
          }
        }
      })
    return () => {
      cancelled = true
    }
  }, [stationId, pickupId])

  const handleRegister = (e) => {
    e.preventDefault()
    fetch('/api/commuter/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        station_id: stationId,
        pickup_id: pickupId || null,
        departure_time: departureTime,
        min_riders: 4,
      }),
    })
      .then((r) => r.json())
      .then((data) => setRegistration(data))
  }

  const stations = meta?.catchments?.stations || []
  const pickupAreas = optionsData?.pickup_areas || []

  return (
    <div>
      <div className="disclaimer-banner">
        <strong>Estimated &amp; Simulated Options:</strong> Travel times, wait ranges, fares, and
        pooled pickup confirmations are computed from placeholder parameters in{' '}
        <code>assumptions.json</code> and simulated riders. No live booking or real-time tracking.
      </div>

      {/* Controls */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Choose Your Station &amp; Home Pickup Area</h2>
          <span className="badge-sim">Estimated / Simulated</span>
        </div>
        <div className="controls-bar">
          <div className="control-group">
            <label>
              <span>Metro Station</span>
            </label>
            <select
              value={stationId}
              onChange={(e) => {
                setStationId(e.target.value)
                setPickupId('')
                setRegistration(null)
              }}
            >
              {stations.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.line})
                </option>
              ))}
            </select>
          </div>
          <div className="control-group">
            <label>
              <span>Home Pickup Area</span>
              <span>{optionsData ? `${optionsData.distance_km} km` : ''}</span>
            </label>
            <select value={pickupId} onChange={(e) => setPickupId(e.target.value)}>
              {pickupAreas.map((z) => (
                <option key={z.pickup_id} value={z.pickup_id}>
                  {z.label} ({z.distance_to_station_km} km)
                </option>
              ))}
            </select>
          </div>
          <div className="control-group">
            <label>
              <span>Departure Time</span>
            </label>
            <input
              type="time"
              value={departureTime}
              onChange={(e) => setDepartureTime(e.target.value)}
            />
          </div>
        </div>
      </div>

      {/* Option Comparison */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">
            Last-Mile Option Comparison ({optionsData?.station_name || stationId})
          </h3>
          <span className="badge-sim">All values are estimates</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Mode</th>
                <th>Travel Time (Est.)</th>
                <th>Wait Range (Est.)</th>
                <th>Total Time Range (Est.)</th>
                <th>Estimated Cost</th>
              </tr>
            </thead>
            <tbody>
              {(optionsData?.options || []).map((opt) => (
                <tr key={opt.mode}>
                  <td>
                    <strong>{opt.label}</strong>
                  </td>
                  <td>{opt.travel_time_min} min</td>
                  <td>
                    {opt.wait_range_min[0] === opt.wait_range_min[1]
                      ? `${opt.wait_range_min[0]} min`
                      : `${opt.wait_range_min[0]}–${opt.wait_range_min[1]} min`}
                  </td>
                  <td>
                    <strong>
                      {opt.total_time_range_min[0]}–{opt.total_time_range_min[1]} min
                    </strong>
                  </td>
                  <td>
                    <strong>₹{opt.estimated_cost_inr}</strong>{' '}
                    <span className="stat-label">(est.)</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pooled Ride Registration */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Pooled Ride Registration (Simulated)</h3>
          <span className="badge-sim">Simulated data</span>
        </div>
        <p className="stat-label" style={{ marginBottom: '0.85rem' }}>
          Matches your chosen home area and departure time against simulated riders in a 10-minute
          pickup slot. Confirmed when at least 4 riders share the slot.
        </p>
        <form onSubmit={handleRegister}>
          <button type="submit" className="btn btn-primary">
            Register for Pooled Pickup
          </button>
        </form>

        {registration && (
          <div
            style={{
              marginTop: '1rem',
              padding: '0.9rem 1rem',
              borderRadius: '8px',
              border: '1px solid var(--border)',
              background: '#f8fafc',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
              <strong>
                {registration.assigned_pickup_label} • Slot {registration.slot_time}
              </strong>
              <span className={registration.status === 'confirmed' ? 'badge-ok' : 'badge-warn'}>
                {registration.status}
              </span>
            </div>
            <div style={{ fontSize: '0.9rem' }}>
              <div>Riders in slot (including you): <strong>{registration.riders_in_slot_including_you} / {registration.min_riders_required}</strong></div>
              <div>Estimated cost per rider: <strong>₹{registration.estimated_cost_per_rider_inr}</strong> (estimate)</div>
              <div style={{ marginTop: '0.35rem' }}>{registration.recommendation}</div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

