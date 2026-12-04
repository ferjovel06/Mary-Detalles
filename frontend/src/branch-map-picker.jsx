import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { circleMarker, map, tileLayer } from 'leaflet'
import 'leaflet/dist/leaflet.css'

const nicaragua = [12.8, -85.1]

export default function BranchMapPicker({ position, onSelect, disabled }) {
  const container = useRef(null)
  const instance = useRef(null)
  const marker = useRef(null)
  const [unavailable, setUnavailable] = useState(false)
  const initialPosition = useEffectEvent(() => position)
  const select = useEffectEvent(latLng => {
    if (!disabled) {
      const { lat, lng } = latLng.wrap()
      onSelect([lat, lng])
    }
  })

  useEffect(() => {
    const initial = initialPosition()
    const picker = map(container.current, { scrollWheelZoom: false }).setView(initial ?? nicaragua, initial ? 16 : 7)
    instance.current = picker
    const tiles = tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a>',
    })
    tiles.on('tileerror', () => setUnavailable(true))
    tiles.on('tileload', () => setUnavailable(false))
    tiles.addTo(picker)
    picker.on('click', event => select(event.latlng))
    return () => {
      picker.remove()
      instance.current = null
      marker.current = null
    }
  }, [])

  useEffect(() => {
    marker.current?.remove()
    if (position) {
      const picker = instance.current
      if (!picker.getBounds().contains(position)) picker.setView(position, 16)
      marker.current = circleMarker(position, { color: '#673873', fillOpacity: .85, interactive: false }).addTo(picker)
    }
  }, [position])

  return <>
    <div ref={container} className="md-map-picker" aria-label="Mapa para seleccionar la ubicación de la sucursal" />
    {unavailable && <p role="status">El mapa no se pudo cargar. Podés pegar el enlace de ubicación.</p>}
    <div className="md-actions">
      <button type="button" className="md-button md-outline" disabled={disabled || unavailable} onClick={() => {
        const { lat, lng } = instance.current.getCenter().wrap()
        onSelect([lat, lng])
      }}>Marcar el centro del mapa</button>
    </div>
  </>
}
