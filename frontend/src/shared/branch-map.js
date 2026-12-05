const osm = 'https://www.openstreetmap.org'

export function mapLink(position) {
  const [lat, lon] = position.map(value => Number(value.toFixed(6)))
  return `${osm}/?mlat=${lat}&mlon=${lon}#map=17/${lat}/${lon}`
}

export function mapPosition(value) {
  if (!URL.canParse(value)) return null
  const url = new URL(value)
  const osmLink = url.origin === osm && url.pathname === '/'
  const googleLink = url.origin === 'https://www.google.com' && url.pathname === '/maps/search/'
  const coords = osmLink ? [url.searchParams.get('mlat'), url.searchParams.get('mlon')]
    : googleLink ? url.searchParams.get('query')?.split(',') : null
  if (coords?.length !== 2 || coords.some(value => !value?.trim())) return null
  const [lat, lon] = coords.map(Number)
  return Math.abs(lat) <= 85 && Math.abs(lon) <= 180 ? [lat, lon] : null
}

export function embeddedMap(value) {
  const position = mapPosition(value)
  if (position) {
    const [lat, lon] = position
    const query = new URLSearchParams({
      bbox: [lon - .006, lat - .004, lon + .006, lat + .004].join(','),
      layer: 'mapnik', marker: position.join(','),
    })
    return `${osm}/export/embed.html?${query}`
  }
  if (!URL.canParse(value)) return ''
  const url = new URL(value)
  const isGoogle = url.origin === 'https://www.google.com' && url.pathname === '/maps/embed'
  const isOsm = url.origin === osm && url.pathname === '/export/embed.html'
  return isGoogle || isOsm ? url.href : ''
}
