import React, { useEffect, useRef } from 'react'
import L from 'leaflet'

export default function CatchmentMap({
  catchments,
  selectedStationId,
  riders = [],
  pickupPoints = [],
}) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const layerGroupRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    const map = L.map(containerRef.current).setView([18.5204, 73.8567], 12)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map)
    layerGroupRef.current = L.layerGroup().addTo(map)
    mapRef.current = map

    return () => {
      map.remove()
      mapRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    const group = layerGroupRef.current
    if (!map || !group || !catchments?.stations?.length) return

    group.clearLayers()

    const selected =
      catchments.stations.find((s) => s.id === selectedStationId) ||
      catchments.stations[0]

    // Draw isochrones and station markers
    catchments.stations.forEach((st) => {
      const isSelected = st.id === selected.id
      if (st.isochrones_geojson) {
        L.geoJSON(st.isochrones_geojson, {
          style: (feature) => {
            const mins = feature?.properties?.minutes
            return {
              color: isSelected ? '#1a56db' : '#64748b',
              weight: isSelected ? 2 : 1,
              fillColor: mins === 10 ? '#3b82f6' : '#93c5fd',
              fillOpacity: isSelected ? (mins === 10 ? 0.22 : 0.12) : 0.05,
            }
          },
        }).addTo(group)
      }

      L.circleMarker([st.lat, st.lng], {
        radius: isSelected ? 9 : 6,
        color: '#0f172a',
        weight: 2,
        fillColor: isSelected ? '#ef4444' : '#64748b',
        fillOpacity: 1,
      })
        .bindPopup(
          `<strong>${st.name} Metro</strong> (${st.line})<br/>Profile: ${st.land_use_profile}<br/>Coords verified: ${st.verified ? 'Yes' : 'No (placeholder)'}`,
        )
        .addTo(group)
    })

    // Draw simulated riders
    riders.slice(0, 300).forEach((r) => {
      L.circleMarker([r.home_lat, r.home_lng], {
        radius: 2.5,
        color: '#2563eb',
        weight: 0,
        fillColor: '#2563eb',
        fillOpacity: 0.45,
      }).addTo(group)
    })

    // Draw DBSCAN pooled pickup zones
    pickupPoints.forEach((p) => {
      L.circleMarker([p.lat, p.lng], {
        radius: 7,
        color: '#065f46',
        weight: 2,
        fillColor: '#10b981',
        fillOpacity: 0.85,
      })
        .bindPopup(
          `<strong>${p.label}</strong> (Simulated)<br/>Riders in zone: ${p.total_riders_in_zone}<br/>Dist to station: ${p.distance_to_station_km} km<br/>Est. shuttle fare: ₹${p.estimated_cost_per_rider_inr}`,
        )
        .addTo(group)
    })

    if (selected) {
      map.setView([selected.lat, selected.lng], 14)
    }
  }, [catchments, selectedStationId, riders, pickupPoints])

  return <div ref={containerRef} className="map-box" />
}

