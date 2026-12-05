import { useEffect, useState } from 'react'
import { getStaffSession, staffSession } from '../crm/api'

const base = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const customerKey = 'mary-detalles-cliente'
export function getCustomerSession() {
  return JSON.parse(sessionStorage.getItem(customerKey) || 'null')
}
export function customerSession(value) {
  if (value) sessionStorage.setItem(customerKey, JSON.stringify(value))
  else sessionStorage.removeItem(customerKey)
}

function errorText(value) {
  if (!value) return ''
  if (typeof value === 'string') return value
  return Object.values(value).map(errorText).filter(Boolean).join(' ')
}

async function request(path, { method = 'GET', data, staff = false, customer = false, signal } = {}) {
  const token = staff ? getStaffSession()?.access : customer ? getCustomerSession()?.access : null
  const multipart = data instanceof FormData
  const response = await fetch(base + '/api' + path, {
    method,
    signal,
    headers: {
      Accept: 'application/json',
      ...(data !== undefined && !multipart && { 'Content-Type': 'application/json' }),
      ...(token && { Authorization: 'Bearer ' + token }),
    },
    ...(data !== undefined && { body: multipart ? data : JSON.stringify(data) }),
  })
  if (response.status === 204) return null
  const result = await response.json().catch(() => null)
  if (!response.ok) {
    if (staff && response.status === 401 && token && token === getStaffSession()?.access) {
      staffSession(null)
      window.dispatchEvent(new Event('commerce-session-ended'))
    }
    if (customer && response.status === 401 && token && token === getCustomerSession()?.access) {
      customerSession(null)
      window.dispatchEvent(new Event('customer-session-ended'))
    }
    throw new Error(errorText(result?.detail ?? result) || 'No pudimos procesar la solicitud. HTTP ' + response.status)
  }
  if (result === null) throw new Error('El servidor devolvió una respuesta inesperada.')
  return result
}

export const browse = (path, options) => request('/comercio/' + path, options)
export const manage = (path, options) => browse('gestion/' + path, { ...options, staff: true })
export const customerApi = (path, options) => browse('clientes/' + path, { ...options, customer: true })
export const login = (username, password) => request('/auth/token/', { method: 'POST', data: { username, password } })
export const rows = (data) => Array.isArray(data) ? data : data?.results ?? []
export const photoSource = (url) => url?.startsWith('/api/') ? base + url : url

export function useResource(path, loader = browse) {
  const [result, setResult] = useState(null)
  const [version, setVersion] = useState(0)
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    loader(path, { signal: controller.signal })
      .then(data => setResult({ path, version, data }))
      .catch(error => {
        if (!controller.signal.aborted) setResult({ path, version, error: error.message })
      })
    return () => controller.abort()
  }, [path, loader, version])

  const reload = () => setVersion(value => value + 1)
  return result && result.path === path && result.version === version
    ? { ...result, reload }
    : { loading: Boolean(path), reload }
}
