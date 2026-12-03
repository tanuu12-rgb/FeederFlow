import React, { useEffect, useState } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import CatchmentMap from './CatchmentMap.jsx'

export default function OperatorDashboard({ meta, initialScenario = false }) {
  const [fleetSize, setFleetSize] = useState(12)
  const [conversionRate, setConversionRate] = useState(0.08)
  const [feederShare, setFeederShare] = useState(0.28)
  const [stationId, setStationId] = useState('vanaz')
  const [timeBand, setTimeBand] = useState('morning_peak')
  const [minRiders, setMinRiders] = useState(4)

  const [allocation, setAllocation] = useState(null)
  const [pooling, setPooling] = useState(null)
  const [simRiders, setSimRiders] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (initialScenario) {
      setFleetSize(10)
      setStationId('vanaz')
      setTimeBand('morning_peak')
    }
  }, [initialScenario])

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    const params = new URLSearchParams({
      fleet_size: String(fleetSize),
      conversion_rate: String(conversionRate),
      feeder_share: String(feederShare),
    })
    fetch(`/api/allocation?${params}`)
      .then((r) => r.json())
      .then((data) => {
        if (!cancelled) setAllocation(data)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [fleetSize, conversionRate, feederShare])

  useEffect(() => {
    let cancelled = false
    const poolParams = new URLSearchParams({
      station_id: stationId,
      time_band: timeBand,
      min_riders: String(minRiders),
      num_riders: '300',
      seed: '42',
    })
    Promise.all([
      fetch(`/api/pooling?${poolParams}`).then((r) => r.json()),
      fetch(`/api/simulate?station_id=${stationId}&time_band=${timeBand}&num_riders=300&seed=42`).then((r) =>
        r.json(),
      ),
    ]).then(([poolData, simData]) => {
      if (!cancelled) {
        setPooling(poolData)
        setSimRiders(simData.riders || [])
      }
    })
    return () => {
      cancelled = true
    }
  }, [stationId, timeBand, minRiders])

  const chartData = (allocation?.allocations || []).map((a) => ({
    name: `${a.station_name} (${a.time_band.replace('_peak', '').replace('morning', 'AM').replace('evening', 'PM').replace('midday', 'Mid')})`,
    Covered: a.covered_band_riders.central,
    Uncovered: a.uncovered_band_riders.central,
  }))

  const totCov = allocation?.totals?.covered_band_riders
  const totUncov = allocation?.totals?.uncovered_band_riders

  return (
    <div>
      <div className="disclaimer-banner">
        <strong>Simulated &amp; Assumption-Based Data:</strong> All demand, synthetic riders,
        bus allocations, and pickup clusters are generated from placeholder parameters in{' '}
        <code>assumptions.json</code> and unverified station coordinates in{' '}
        <code>stations.json</code>.
      </div>

      {/* Controls Card */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Fleet &amp; Sensitivity Controls</h2>
          <span className="badge-sim">Simulated data</span>
        </div>
        <div className="controls-bar">
          <div className="control-group">
            <label>
              <span>Bus Fleet Size (per band)</span>
              <span>{fleetSize} buses</span>
            </label>
            <input
              type="range"
              min="0"
              max="25"
              step="1"
              value={fleetSize}
              onChange={(e) => setFleetSize(Number(e.target.value))}
            />
          </div>
          <div className="control-group">
            <label>
              <span>Catchment Conversion Rate</span>
              <span>{(conversionRate * 100).toFixed(1)}%</span>
            </label>
            <input
              type="range"
              min="0.02"
              max="0.20"
              step="0.01"
              value={conversionRate}
              onChange={(e) => setConversionRate(Number(e.target.value))}
            />
          </div>
          <div className="control-group">
            <label>
              <span>Motorized Feeder Share</span>
              <span>{(feederShare * 100).toFixed(0)}%</span>
            </label>
            <input
              type="range"
              min="0.10"
              max="0.60"
              step="0.02"
              value={feederShare}
              onChange={(e) => setFeederShare(Number(e.target.value))}
            />
          </div>
          <div className="control-group">
            <label>
              <span>Pooled Pickup Min Riders</span>
              <span>{minRiders} riders</span>
            </label>
            <input
              type="range"
              min="2"
              max="10"
              step="1"
              value={minRiders}
              onChange={(e) => setMinRiders(Number(e.target.value))}
            />
          </div>
        </div>
      </div>

      {/* KPI Summary */}
      <div className="grid-4">
        <div className="card">
          <div className="stat-label">Covered Demand (All Bands)</div>
          <div className="stat-value">
            {totCov ? `${totCov.central.toLocaleString()}` : '—'}
          </div>
          <div className="stat-label">
            Range: {totCov ? `${totCov.low} – ${totCov.high}` : '—'} riders (Assumption)
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Uncovered Demand (All Bands)</div>
          <div className="stat-value">
            {totUncov ? `${totUncov.central.toLocaleString()}` : '—'}
          </div>
          <div className="stat-label">
            Range: {totUncov ? `${totUncov.low} – ${totUncov.high}` : '—'} riders (Assumption)
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Bus Capacity Used</div>
          <div className="stat-value">
            {allocation ? `${allocation.bus_effective_capacity_per_hr}` : '—'} /hr
          </div>
          <div className="stat-label">32 seats × 75% load × 2 trips/hr</div>
        </div>
        <div className="card">
          <div className="stat-label">Confirmed Pooled Runs ({stationId.toUpperCase()})</div>
          <div className="stat-value">
            {pooling ? `${pooling.summary.confirmed_runs} / ${pooling.summary.total_runs}` : '—'}
          </div>
          <div className="stat-label">
            {pooling ? `${pooling.summary.confirmed_riders} riders pooled (Simulated)` : '—'}
          </div>
        </div>
      </div>

      {/* Chart + Map */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Covered vs. Uncovered Demand (Central Est.)</h3>
            <span className="badge-sim">Assumption</span>
          </div>
          <div style={{ width: '100%', height: 320 }}>
            <ResponsiveContainer>
              <BarChart data={chartData} margin={{ top: 10, right: 12, left: 0, bottom: 35 }}>
                <XAxis dataKey="name" angle={-20} textAnchor="end" interval={0} fontSize={11} />
                <YAxis fontSize={11} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Covered" stackId="a" fill="#0f9d58" />
                <Bar dataKey="Uncovered" stackId="a" fill="#f59e0b" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Catchment Isochrones &amp; Simulated Clusters</h3>
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
              <select
                value={stationId}
                onChange={(e) => setStationId(e.target.value)}
                aria-label="Select station"
              >
                {(meta?.catchments?.stations || []).map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              <select
                value={timeBand}
                onChange={(e) => setTimeBand(e.target.value)}
                aria-label="Select time band"
              >
                <option value="morning_peak">Morning Peak</option>
                <option value="midday">Midday</option>
                <option value="evening_peak">Evening Peak</option>
              </select>
            </div>
          </div>
          <CatchmentMap
            catchments={meta?.catchments}
            selectedStationId={stationId}
            riders={simRiders}
            pickupPoints={pooling?.pickup_points || []}
          />
          <div className="stat-label" style={{ marginTop: '0.45rem' }}>
            Blue dots: 300 simulated riders • Green circles: DBSCAN pickup zones • Shaded rings: 10 &amp; 20 min walk
          </div>
        </div>
      </div>

      {/* Ranked Table of Unserved Demand & Fleet Allocation */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">
            Ranked Stations &amp; Time Bands by Unserved Demand {loading ? '(Updating...)' : ''}
          </h3>
          <span className="badge-sim">Simulated data</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Station</th>
                <th>Time Band</th>
                <th>Peak Dir</th>
                <th>Demand / hr (Low–High)</th>
                <th>Buses Allocated (Needed)</th>
                <th>Headway</th>
                <th>Covered (Band)</th>
                <th>Uncovered (Band)</th>
                <th>Recommended Mode</th>
              </tr>
            </thead>
            <tbody>
              {(allocation?.allocations || []).map((row) => (
                <tr key={`${row.station_id}-${row.time_band}`}>
                  <td>
                    <strong>{row.station_name}</strong>
                    <div className="stat-label">{row.land_use_profile.replace('_', ' ')}</div>
                  </td>
                  <td>{row.time_band_label}</td>
                  <td style={{ textTransform: 'capitalize' }}>{row.dominant_direction}</td>
                  <td>
                    <strong>{row.demand_per_hr.central}</strong>{' '}
                    <span className="stat-label">
                      ({row.demand_per_hr.low}–{row.demand_per_hr.high})
                    </span>
                  </td>
                  <td>
                    <strong>{row.buses_allocated}</strong>{' '}
                    <span className="stat-label">
                      (need {row.buses_needed_range.low}–{row.buses_needed_range.high})
                    </span>
                  </td>
                  <td>{row.headway_min ? `${row.headway_min} min` : '—'}</td>
                  <td>
                    {row.covered_band_riders.central}{' '}
                    <span className="stat-label">
                      ({row.covered_band_riders.low}–{row.covered_band_riders.high})
                    </span>
                  </td>
                  <td>
                    <strong>{row.uncovered_band_riders.central}</strong>{' '}
                    <span className="stat-label">
                      ({row.uncovered_band_riders.low}–{row.uncovered_band_riders.high})
                    </span>
                  </td>
                  <td>
                    <span className={row.below_bus_threshold ? 'badge-warn' : 'badge-ok'}>
                      {row.recommended_mode}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pooled Pickups Preview Table */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">
            Simulated Pooled Pickup Slots — {pooling?.station_name || stationId}
          </h3>
          <span className="badge-sim">Simulated data</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Pickup Zone</th>
                <th>10-Min Slot</th>
                <th>Riders</th>
                <th>Dist to Station</th>
                <th>Est. Cost / Rider</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {(pooling?.runs || []).slice(0, 12).map((run) => (
                <tr key={run.run_id}>
                  <td>{run.pickup_label}</td>
                  <td>{run.slot_time}</td>
                  <td>
                    {run.rider_count} / {run.min_riders_required}
                  </td>
                  <td>{run.distance_to_station_km} km</td>
                  <td>₹{run.estimated_cost_per_rider_inr}</td>
                  <td>
                    <span className={run.status === 'confirmed' ? 'badge-ok' : 'badge-warn'}>
                      {run.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

