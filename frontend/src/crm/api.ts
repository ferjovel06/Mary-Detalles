import { crmLocation, isCrmPath, loginRoute } from './crm-navigation'
import { ApiValidationError, validationMessages } from './api-errors'

export const estados = ['nuevo', 'contactado', 'cotizado', 'ganado', 'perdido'] as const
export const fuentes = ['whatsapp', 'instagram', 'facebook', 'web', 'presencial', 'referido', 'otro'] as const
export const tipos = ['llamada', 'whatsapp', 'correo', 'reunion'] as const
export type Estado = typeof estados[number]
type Fuente = typeof fuentes[number]
export type Tipo = typeof tipos[number]
export type Session = { access: string; usuario: { username: string; rol: 'vendedor' | 'administrador' } }
export type Input = { nombre: string; correo: string; telefono: string; interes: string; mensaje: string; fuente: Fuente; asignado_a?: string | null }
export type Lead = Input & { id: number; creado_en: string; actualizado_en: string; estado: Estado; asignado_a: string | null }
export type Interaction = { id: number; lead: number; tipo: Tipo | 'cambio_estado'; nota: string; fecha: string; registrada_por: string | null }
type Filters = { q: string; estado: string; fuente: string }
type Metrics = { total: number; por_estado: Record<string, number>; por_fuente: Record<string, number>; tasa_conversion: number }
export const siguientesEstados: Record<Estado, readonly Estado[]> = {
  nuevo: ['contactado', 'perdido'],
  contactado: ['cotizado', 'perdido'],
  cotizado: ['ganado', 'perdido'],
  ganado: [],
  perdido: [],
}

export const demo = import.meta.env.MODE === 'demo' || import.meta.env.VITE_USE_MOCKS === 'true'
const base = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const staffKey = 'crm-session'
const sessionKey = demo ? 'crm-session-demo' : staffKey
export const getStaffSession = (): Session | null => {
  const existing = JSON.parse(sessionStorage.getItem(staffKey) || 'null') as Session | null
  return existing?.access === 'demo' ? null : existing
}
export const getSession = (): Session | null => demo
  ? JSON.parse(sessionStorage.getItem(sessionKey) || 'null')
  : getStaffSession()
function saveSession(key: string, value: Session | null) {
  if (value) sessionStorage.setItem(key, JSON.stringify(value))
  else sessionStorage.removeItem(key)
}
export const session = (value: Session | null) => saveSession(sessionKey, value)
export const staffSession = (value: Session | null) => saveSession(staffKey, value)
async function request<T>(path: string, method = 'GET', data?: object): Promise<T> {
  const token = path === '/auth/token/' ? undefined : getSession()?.access
  let response: Response
  try {
    response = await fetch(base + '/api' + path, {
      method, headers: { Accept: 'application/json', ...(data && { 'Content-Type': 'application/json' }), ...(token && { Authorization: 'Bearer ' + token }) },
      ...(data && { body: JSON.stringify(data) }),
    })
  } catch {
    throw new Error('No se pudo conectar con la API. Intentá de nuevo.')
  }
  const isJson = response.headers.get('content-type')?.includes('application/json')
  if (!response.ok) {
    if (response.status === 401 && token && getSession()?.access === token) {
      session(null)
      const current = window.location.hash.slice(1)
      const { path: currentPath } = crmLocation(current)
      if (current && isCrmPath(currentPath) && currentPath !== '/login') {
        window.location.replace('#' + loginRoute(current, true))
      }
    }
    const result = isJson ? await response.json().catch(() => null) : null
    const detail = result && typeof result === 'object'
      ? result.detail || Object.values(result).flat().join(' ')
      : ''
    const fallback = response.status === 403 ? 'No tenés permiso para realizar esta acción.'
      : response.status === 404 ? 'No se encontró el recurso solicitado.'
      : 'La API respondió con un error HTTP ' + response.status + '.'
    if (response.status === 400) {
      throw new ApiValidationError(detail || fallback, validationMessages(result))
    }
    throw new Error(detail || fallback)
  }
  if (!isJson) throw new Error('La API devolvió una respuesta en un formato inesperado.')
  return response.json()
}
const names = ['Alicia Robles', 'Bruno Duarte', 'Clara Fuentes', 'Daniel Pineda', 'Elisa Castillo', 'Fabio Sequeira', 'Gabriela Valle', 'Hugo Mora', 'Inés Prado', 'Javier Cruz', 'Karen Soto', 'Leo Reyes', 'Marina Selva', 'Nicolás Ríos', 'Olivia Cano']
const products = ['Taza con nombre', 'Arreglo de rosas', 'Caja sorpresa', 'Peluche personalizado', 'Regalo de graduación']
const initial: Lead[] = names.map((nombre, i) => {
  const day = new Date(Date.UTC(2026, 10, 26 - i, 16)).toISOString()
  return { id: i+1, nombre, correo: 'lead'+(i+1)+'@example.test', telefono: '8000'+String(i+1).padStart(4,'0'), interes: products[i%5], mensaje: '', asignado_a: 'vendedor', estado: estados[i%5], fuente: fuentes[i%7], creado_en: day, actualizado_en: day }
})
const leads = (): Lead[] => JSON.parse(localStorage.getItem('crm-leads-v1') || 'null') ?? initial
const log = (): Interaction[] => JSON.parse(localStorage.getItem('crm-log-v1') || '[]')
const storeLeads = (items: Lead[]) => localStorage.setItem('crm-leads-v1', JSON.stringify(items))
const path = (id: number) => '/leads/' + id + '/'
function demoUser() {
  const user = getSession()?.usuario
  if (!user) throw new Error('Iniciá sesión para acceder al CRM.')
  return user
}
function visibleLeads() {
  const user = demoUser()
  return user.rol === 'administrador' ? leads() : leads().filter(lead => lead.asignado_a === user.username || lead.asignado_a === null)
}
export function canFollowUp(lead: Lead, user = getSession()?.usuario) {
  return !!user && (user.rol === 'administrador' || lead.asignado_a === user.username)
}
type InteractionInput = Pick<Interaction, 'tipo' | 'nota' | 'fecha'>
function saveDemoInteraction(id: number, input: InteractionInput) {
  const items = log()
  const item = {...input, lead: id, id: Math.max(0,...items.map(x=>x.id))+1, registrada_por: demoUser().username}
  localStorage.setItem('crm-log-v1', JSON.stringify([...items, item]))
  return item
}
async function find(id: number) {
  if (!demo) return request<Lead>(path(id))
  const found = visibleLeads().find(lead => lead.id === id)
  if (!found) throw new Error('No se encontró el lead.')
  return found
}
export const api = {
  async login(username: string, password: string): Promise<Session> {
    if (!demo) return request('/auth/token/', 'POST', {username, password})
    if (!['vendedor','admin'].includes(username) || password !== 'demo') throw new Error('Usuario o contraseña incorrectos.')
    return { access: 'demo', usuario: { username, rol: username === 'admin' ? 'administrador' : 'vendedor' } }
  },
  async sellers() {
    if (!demo) return request<string[]>('/vendedores/')
    if (demoUser().rol !== 'administrador') throw new Error('Se requiere el rol de administrador del CRM.')
    return ['vendedor']
  },
  async list(filters: Filters) {
    if (!demo) return request<Lead[]>('/leads/?'+new URLSearchParams(filters))
    const q = filters.q.trim().toLowerCase()
    return visibleLeads().filter(item => (!filters.estado || item.estado === filters.estado) && (!filters.fuente || item.fuente === filters.fuente) &&
      [item.nombre,item.correo,item.telefono,item.interes].some(v => v.toLowerCase().includes(q)))
  },
  find,
  async save(input: Input, id?: number) {
    if (!demo) return request<Lead>(id ? path(id) : '/leads/', id ? 'PUT' : 'POST', input)
    const prior = id ? await find(id) : undefined
    const all = leads()
    const now = new Date().toISOString()
    const user = demoUser()
    const assignee = input.asignado_a === undefined ? prior?.asignado_a ?? null : input.asignado_a
    if (user.rol === 'vendedor' && input.asignado_a !== undefined && (assignee !== user.username || (prior && prior.asignado_a !== user.username))) {
      throw new Error('No tenés permiso para cambiar la asignación del lead.')
    }
    if (user.rol === 'administrador' && assignee !== null && assignee !== 'vendedor' && assignee !== prior?.asignado_a) {
      throw new Error('No se encontró el usuario vendedor.')
    }
    const item: Lead = { ...input, id: id ?? Math.max(0, ...all.map(x => x.id))+1, estado: prior?.estado ?? 'nuevo',
      creado_en: prior?.creado_en ?? now, actualizado_en: now, asignado_a: user.rol === 'vendedor' && !prior ? user.username : assignee }
    storeLeads(prior ? all.map(x => x.id === id ? item : x) : [item, ...all])
    return item
  },
  async status(id: number, estado: Estado) {
    if (!demo) return request<Lead>(path(id)+'estado/', 'PATCH', {estado})
    const lead = await find(id)
    if (!canFollowUp(lead)) throw new Error('Esta acción requiere un lead asignado a tu cuenta.')
    if (lead.estado === estado) return lead
    if (!siguientesEstados[lead.estado].includes(estado)) throw new Error('El cambio de estado no está permitido.')
    const item = { ...lead, estado, actualizado_en: new Date().toISOString() }
    storeLeads(leads().map(x => x.id === id ? item : x))
    saveDemoInteraction(id, {tipo: 'cambio_estado', nota: `De ${lead.estado} a ${estado}.`, fecha: item.actualizado_en})
    return item
  },
  async interactions(id: number) {
    if (!demo) return request<Interaction[]>(path(id)+'interacciones/')
    await find(id)
    return log().filter(item => item.lead === id).sort((a,b) => b.fecha.localeCompare(a.fecha) || b.id-a.id)
  },
  async add(id: number, input: Omit<InteractionInput, 'tipo'> & { tipo: Tipo }) {
    if (!demo) return request<Interaction>(path(id)+'interacciones/', 'POST', input)
    if (!canFollowUp(await find(id))) throw new Error('Esta acción requiere un lead asignado a tu cuenta.')
    return saveDemoInteraction(id, input)
  },
  async metrics(): Promise<Metrics> {
    if (!demo) return request('/metricas/')
    const user = demoUser()
    const all = user.rol === 'administrador' ? leads() : leads().filter(lead => lead.asignado_a === user.username)
    const count = (keys: readonly string[], field: 'estado'|'fuente') => Object.fromEntries(keys.map(key => [key,all.filter(x=>x[field]===key).length]))
    const por_estado = count(estados,'estado')
    return {total:all.length,por_estado,por_fuente:count(fuentes,'fuente'),tasa_conversion: all.length ? Math.round(10000*por_estado.ganado/all.length)/100 : 0}
  },
}
