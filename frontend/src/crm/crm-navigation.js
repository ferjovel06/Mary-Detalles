export function crmLocation(target) {
  const [rawPath, search = ''] = target.split('?', 2)
  const path = rawPath.replace(/\/+$/, '') || '/leads'
  return { path, params: new URLSearchParams(search) }
}

export const isCrmPath = (path) => /^\/(leads(?:\/|$)|metricas$|login$|kanban$)/.test(path)

export function listReturn(value) {
  if (!value) return '/leads'
  const { path, params } = crmLocation(value)
  if (path === '/kanban') return path
  if (path !== '/leads') return '/leads'
  return leadListing(Object.fromEntries(params))
}

export function leadListing(filters) {
  const params = new URLSearchParams()
  for (const key of ['q', 'estado', 'fuente']) {
    if (filters[key]) params.set(key, filters[key])
  }
  return params.size ? '/leads?' + params : '/leads'
}

export function withReturn(path, returnTo) {
  const from = listReturn(returnTo)
  return from === '/leads' ? path : path + '?' + new URLSearchParams({ volver: from })
}

export function loginDestination(value) {
  if (!value) return '/leads'
  const { path, params } = crmLocation(value)
  if (path === '/leads') return leadListing(Object.fromEntries(params))
  if (path === '/kanban' || path === '/metricas') return path
  if (/^\/leads\/(?:nuevo|[1-9]\d*(?:\/editar)?)$/.test(path)) return withReturn(path, params.get('volver'))
  return '/leads'
}

export function loginRoute(current, expired = false) {
  const params = new URLSearchParams({ continuar: loginDestination(current) })
  if (expired) params.set('motivo', 'sesion')
  return '/login?' + params
}
