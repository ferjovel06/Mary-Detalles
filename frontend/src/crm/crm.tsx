import { useEffect, useState } from 'react'
import type { DragEvent, FormEvent } from 'react'
import { api, canFollowUp, demo, estados, fuentes, tipos, getSession, session, siguientesEstados } from './api'
import type { Estado, Input, Lead, Session, Tipo } from './api'
import { crmLocation, leadListing, listReturn, loginDestination, loginRoute, withReturn } from './crm-navigation'
import maryDetallesLogo from '../assets/mary-detalles-logo.png'
import { emptyFeedback, formFeedback } from './api-errors'
import FormField from './FormField'

const route = () => window.location.hash.slice(1) || '/leads'
const go = (path: string) => window.location.replace('#' + path)
const labels: Record<string, string> = { whatsapp: 'WhatsApp', web: 'Formulario web', reunion: 'Reunión', cambio_estado: 'Cambio de estado' }
const label = (value: string) => labels[value] || value.charAt(0).toUpperCase()+value.slice(1)
const options = (items: readonly string[]) => items.map(value => <option key={value} value={value}>{label(value)}</option>)
const formatDate = (value: string) => new Intl.DateTimeFormat('es-NI', {dateStyle:'medium'}).format(new Date(value))
const formatDateTime = (value: string) => new Intl.DateTimeFormat('es-NI', {dateStyle:'medium',timeStyle:'short'}).format(new Date(value))
const message = (error: unknown) => error instanceof Error ? error.message : 'Ocurrió un error.'
const notice = (error: string) => error && <p className="error" role="alert">{error}</p>
const loadError = (error: string, retry: () => void) => error && <>
  {notice(error)}<button type="button" className="secondary" onClick={retry}>Reintentar</button>
</>
const badge = (estado: string) => <span className={'badge '+estado}>{label(estado)}</span>

function useData<T>(request: () => Promise<T>, revision?: string) {
  const [data,setData] = useState<T>()
  const [error,setError] = useState('')
  const [attempt,setAttempt] = useState(0)
  useEffect(() => {
    let active = true
    request().then(result => { if(active){setData(result);setError('')} }).catch(reason => { if(active)setError(message(reason)) })
    return () => { active = false }
  },[request,revision,attempt])
  return {data,error,setData,retry: () => { setError(''); setAttempt(value => value + 1) }}
}

function Login({expired,onLogin}:{expired:boolean;onLogin:(value: Session)=>void}) {
  const [feedback,setFeedback] = useState(emptyFeedback)
  const [busy,setBusy] = useState(false)
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setBusy(true); setFeedback(emptyFeedback)
    try { onLogin(await api.login(String(data.get('username')).trim(),String(data.get('password')))) }
    catch (reason) { setFeedback(formFeedback(reason, ['username', 'password'])) }
    finally { setBusy(false) }
  }
  return <main className="login"><section className="panel login-card">
    <img src={maryDetallesLogo} width="112" height="77" alt="" /><h1>Mary Detalles</h1><p>Acceso al CRM</p>
    <form className="stack" onSubmit={submit}>
      <FormField label="Usuario" error={feedback.fields.username}><input name="username" autoComplete="username" required /></FormField>
      <FormField label="Contraseña" error={feedback.fields.password}><input name="password" type="password" autoComplete="current-password" required /></FormField>
      {notice(feedback.message || (expired ? 'Tu sesión venció. Iniciá sesión de nuevo.' : ''))}<button disabled={busy}>{busy?'Ingresando…':'Iniciar sesión'}</button>
    </form>
    {demo && <p className="demo">Demostración · Usuario <b>vendedor</b> o <b>admin</b>, contraseña <b>demo</b>.</p>}
    <p className="after"><a href="#/tienda">← Volver a la tienda</a></p>
  </section></main>
}

type Filters = {q:string;estado:string;fuente:string}

function BackLink({to}: {to:string}) {
  const text = to === '/kanban' ? 'Volver al tablero' : /^\/leads\/\d+/.test(to) ? 'Volver al lead' : 'Volver a leads'
  return <a className="back-link" href={'#' + to}>← {text}</a>
}

function Listing({params}: {params:URLSearchParams}) {
  const [filters,setFilters] = useState({
    q:(params.get('q') ?? '').slice(0,120), estado:params.get('estado') ?? '', fuente:params.get('fuente') ?? '',
  })
  const returnTo = leadListing(filters)
  function changeFilter(field: keyof Filters, value: string) {
    const updated = {...filters,[field]:value}
    setFilters(updated)
    window.history.replaceState(window.history.state, '', '#' + leadListing(updated))
  }
  return <><div className="heading"><div><h1>Leads</h1><p>Contactos y oportunidades comerciales</p></div><a className="button" href={'#' + withReturn('/leads/nuevo', returnTo)}>Registrar lead</a></div>
    <section className="panel"><div className="filters">
      <label>Buscar<input placeholder="Nombre, correo, teléfono o interés" maxLength={120} value={filters.q} onChange={e=>changeFilter('q',e.target.value)}/></label>
      <label>Estado<select value={filters.estado} onChange={e=>changeFilter('estado',e.target.value)}><option value="">Todos</option>{options(estados)}</select></label>
      <label>Fuente<select value={filters.fuente} onChange={e=>changeFilter('fuente',e.target.value)}><option value="">Todas</option>{options(fuentes)}</select></label>
    </div><Results key={returnTo} filters={filters} returnTo={returnTo}/></section></>
}
function Results({filters,returnTo}:{filters:Filters;returnTo:string}) {
  const [request] = useState(() => () => api.list(filters))
  const {data,error,retry} = useData(request)
  if(error) return loadError(error,retry)
  if(!data) return <p role="status">Cargando leads…</p>
  if(!data.length) return <p role="status">No se encontraron leads con estos filtros.</p>
  return <div className="table-wrap"><table><thead><tr><th>Nombre</th><th>Interés</th><th>Fuente</th><th>Estado</th><th>Fecha de registro</th></tr></thead>
    <tbody>{data.map(item=><tr key={item.id}><td><a href={'#' + withReturn('/leads/'+item.id, returnTo)}>{item.nombre}</a></td><td>{item.interes}</td><td>{label(item.fuente)}</td><td>{badge(item.estado)}</td><td>{formatDate(item.creado_en)}</td></tr>)}</tbody></table></div>
}

function SellerAssignment({current, error}: {current: string | null; error?: string}) {
  const {data, error: loadingError, retry} = useData(api.sellers)
  const [selected, setSelected] = useState(current ?? '')

  return <div>
    <FormField label="Usuario vendedor (opcional)" error={error}>
      <select name="asignado_a" value={selected} onChange={event => setSelected(event.target.value)} disabled={!data}>
        <option value="">Sin asignar</option>
        {current && !data?.includes(current) && <option value={current}>{current} (asignación actual)</option>}
        {data?.map(username => <option key={username} value={username}>{username}</option>)}
      </select>
    </FormField>
    {!data && !loadingError && <p role="status">Cargando vendedores…</p>}
    {loadError(loadingError, retry)}
  </div>
}

function Editor({lead,admin,returnTo}:{lead?:Lead;admin:boolean;returnTo:string}) {
  const [feedback,setFeedback] = useState(emptyFeedback)
  const [busy,setBusy] = useState(false)
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    const value = (key:string) => String(values.get(key) || '').trim()
    const input: Input = {nombre:value('nombre'),correo:value('correo'),telefono:value('telefono'),interes:value('interes'),
      fuente:value('fuente') as Input['fuente'],mensaje:value('mensaje')}
    const assignee = value('asignado_a') || null
    if (admin && values.has('asignado_a') && assignee !== (lead?.asignado_a ?? null)) input.asignado_a = assignee
    const required = ['nombre', 'correo', 'telefono', 'interes'] as const
    const missing = required.filter(field => !input[field])
    if (missing.length) {
      setFeedback({ fields: Object.fromEntries(missing.map(field => [field, 'Completá este campo.'])), message: '' })
      return
    }
    setBusy(true);setFeedback(emptyFeedback)
    try { go(withReturn('/leads/'+(await api.save(input,lead?.id)).id, returnTo)) }
    catch(reason){setFeedback(formFeedback(reason, ['nombre', 'correo', 'telefono', 'interes', 'fuente', 'mensaje', ...(admin ? ['asignado_a'] : [])]))}
    finally{setBusy(false)}
  }
  return <><BackLink to={lead ? withReturn('/leads/'+lead.id, returnTo) : returnTo}/><h1>{lead?'Editar lead':'Registrar lead'}</h1>
    <form className="panel grid" onSubmit={submit}>
      <FormField label="Nombre" error={feedback.fields.nombre}><input name="nombre" required maxLength={120} defaultValue={lead?.nombre}/></FormField>
      <FormField label="Correo" error={feedback.fields.correo}><input name="correo" type="email" required maxLength={254} defaultValue={lead?.correo}/></FormField>
      <FormField label="Teléfono" error={feedback.fields.telefono}><input name="telefono" type="tel" required maxLength={25} defaultValue={lead?.telefono}/></FormField>
      <FormField label="Interés" error={feedback.fields.interes}><input name="interes" required maxLength={200} defaultValue={lead?.interes}/></FormField>
      <FormField label="Fuente" error={feedback.fields.fuente}><select name="fuente" defaultValue={lead?.fuente || 'web'}>{options(fuentes)}</select></FormField>
      {admin && <SellerAssignment current={lead?.asignado_a ?? null} error={feedback.fields.asignado_a}/>}
      <FormField label="Mensaje (opcional)" error={feedback.fields.mensaje} wide><textarea name="mensaje" rows={4} maxLength={2000} defaultValue={lead?.mensaje}/></FormField>
      <div className="wide">{notice(feedback.message)}<button disabled={busy}>{busy?'Guardando…':'Guardar lead'}</button></div>
    </form></>
}

function LeadPage({id,edit,admin,returnTo}:{id:number;edit:boolean;admin:boolean;returnTo:string}) {
  const [request] = useState(() => () => api.find(id))
  const {data,error,retry} = useData(request)
  return error ? <><BackLink to={returnTo}/>{loadError(error,retry)}</> : !data ? <p role="status">Cargando lead…</p> : edit ? <Editor lead={data} admin={admin} returnTo={returnTo}/> : <Detail initial={data} returnTo={returnTo}/>
}

function StatusMove({lead,onMove,busy,disabled=false,compact=false,error}: {
  lead: Lead
  onMove: (estado: Estado) => void
  busy: boolean
  disabled?: boolean
  compact?: boolean
  error?: string
}) {
  const allowed = siguientesEstados[lead.estado]
  if (!allowed.length || !canFollowUp(lead)) return null

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const estado = new FormData(event.currentTarget).get('estado') as Estado
    if (!busy && !disabled && allowed.includes(estado)) onMove(estado)
  }

  return <form className={compact ? 'kanban-move' : 'stack after'} onSubmit={submit}>
    <FormField label={compact ? 'Mover a' : 'Nuevo estado'} error={error}>
      <select key={lead.estado} name="estado" aria-label={compact ? `Mover ${lead.nombre} a` : undefined} disabled={busy || disabled}>
        {options(allowed)}
      </select>
    </FormField>
    <button disabled={busy || disabled} aria-label={compact ? `Mover ${lead.nombre}` : undefined}>
      {busy ? 'Guardando…' : compact ? 'Mover' : 'Cambiar estado'}
    </button>
  </form>
}

function loadKanban() {
  return api.list({q: '', estado: '', fuente: ''})
}

function Kanban() {
  const {data,error,setData,retry} = useData(loadKanban)
  const [dragId,setDragId] = useState<number | null>(null)
  const [pendingId,setPendingId] = useState<number | null>(null)
  const [feedback,setFeedback] = useState<{lead: Lead; error?: string; stateError?: string} | null>(null)
  const dragged = data?.find(lead => lead.id === dragId)

  useEffect(() => {
    if (feedback) document.getElementById(`kanban-lead-${feedback.lead.id}`)?.focus()
  }, [feedback])

  async function move(lead: Lead, estado: Estado) {
    if (pendingId !== null || !canFollowUp(lead) || !siguientesEstados[lead.estado].includes(estado)) return
    setFeedback(null)
    setPendingId(lead.id)
    try {
      const updated = await api.status(lead.id, estado)
      setData(current => current?.map(item => item.id === updated.id ? updated : item))
      setFeedback({lead: updated})
    } catch (reason) {
      const failure = formFeedback(reason, ['estado'])
      setFeedback({lead, error: failure.message, stateError: failure.fields.estado})
    } finally {
      setPendingId(null)
    }
  }

  function allowsDrop(estado: Estado) {
    return pendingId === null && dragged && siguientesEstados[dragged.estado].includes(estado)
  }

  function dragStart(event: DragEvent<HTMLElement>, lead: Lead) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', String(lead.id))
    setDragId(lead.id)
  }

  function dragOver(event: DragEvent<HTMLElement>, estado: Estado) {
    if (!allowsDrop(estado)) return
    event.preventDefault()
    event.dataTransfer.dropEffect = 'move'
  }

  function drop(event: DragEvent<HTMLElement>, estado: Estado) {
    event.preventDefault()
    if (dragged && allowsDrop(estado)) void move(dragged, estado)
    setDragId(null)
  }

  return <>
    <div className="heading"><div><h1>Kanban</h1><p>Arrastrá una tarjeta o usá su control «Mover a» para avanzar el lead.</p></div>
      <a href={'#' + withReturn('/leads/nuevo', '/kanban')} className="button">Registrar lead</a>
    </div>
    {error ? loadError(error,retry) : notice(feedback?.error || '')}
    {feedback && !feedback.error && !feedback.stateError && <p role="status">{feedback.lead.nombre} pasó a {label(feedback.lead.estado)}.</p>}
    {!data && !error && <p role="status">Cargando tablero…</p>}
    {data && <div className="kanban-board">
      {estados.map(estado => {
        const items = data.filter(lead => lead.estado === estado)
        return <section key={estado}
          className={`kanban-column${allowsDrop(estado) ? ' kanban-drop' : ''}`}
          aria-labelledby={`kanban-${estado}`}
          onDragOver={event => dragOver(event, estado)}
          onDrop={event => drop(event, estado)}>
          <h2 id={`kanban-${estado}`}><span className={`badge ${estado}`}>{label(estado)}</span> <span>{items.length}</span></h2>
          {items.length === 0 && <p className="kanban-empty">Sin leads</p>}
          {items.map(lead => <article key={lead.id} className="kanban-card"
            draggable={pendingId === null && canFollowUp(lead) && siguientesEstados[lead.estado].length > 0}
            onDragStart={event => dragStart(event, lead)} onDragEnd={() => setDragId(null)}>
            <h3><a id={`kanban-lead-${lead.id}`} href={'#' + withReturn('/leads/'+lead.id, '/kanban')} draggable={false}>{lead.nombre}</a></h3>
            <p>{lead.interes}</p>
            <StatusMove lead={lead} onMove={next => move(lead, next)} busy={pendingId === lead.id} disabled={pendingId !== null} error={feedback?.lead.id === lead.id ? feedback.stateError : undefined} compact/>
          </article>)}
        </section>
      })}
    </div>}
  </>
}

function Detail({initial,returnTo}:{initial:Lead;returnTo:string}) {
  const [lead,setLead] = useState(initial)
  const [feedback,setFeedback] = useState(emptyFeedback)
  const [busy,setBusy] = useState(false)
  async function change(estado: Estado){
    setBusy(true);setFeedback(emptyFeedback)
    try{setLead(await api.status(lead.id,estado))}
    catch(reason){setFeedback(formFeedback(reason, ['estado']))}
    finally{setBusy(false)}
  }
  const phone = lead.telefono.replace(/[^\d+]/g, '')
  return <><BackLink to={returnTo}/><div className="heading"><div><h1>{lead.nombre}</h1><p>{lead.interes}</p></div>
    <a className="button secondary" href={'#' + withReturn('/leads/'+lead.id+'/editar', returnTo)}>Editar lead</a></div>
    <div className="grid"><section className="panel"><h2>Datos de contacto</h2><dl>
      <dt>Correo</dt><dd><a href={'mailto:' + encodeURIComponent(lead.correo).replace('%40', '@')}>{lead.correo}</a></dd>
      <dt>Teléfono</dt><dd>{phone ? <a href={'tel:' + phone}>{lead.telefono}</a> : lead.telefono}</dd><dt>Fuente</dt><dd>{label(lead.fuente)}</dd>
      <dt>Fecha de registro</dt><dd>{formatDate(lead.creado_en)}</dd><dt>Vendedor</dt><dd>{lead.asignado_a || 'Sin asignar'}</dd>
      {lead.mensaje && <><dt>Mensaje</dt><dd>{lead.mensaje}</dd></>}</dl></section>
      <section className="panel"><h2>Estado actual</h2><div aria-live="polite">{badge(lead.estado)}</div>
        <StatusMove lead={lead} onMove={change} busy={busy} error={feedback.fields.estado}/>
        {feedback.message && <div className="after">{notice(feedback.message)}</div>}
      </section></div>
    <Interactions id={lead.id} revision={lead.actualizado_en} canAdd={canFollowUp(lead)}/></>
}

function Interactions({id, revision, canAdd}:{id:number; revision:string; canAdd:boolean}) {
  const [request] = useState(() => () => api.interactions(id))
  const {data,error,setData,retry} = useData(request, revision)
  const [feedback,setFeedback] = useState(emptyFeedback)
  const [busy,setBusy] = useState(false)
  async function submit(event:FormEvent<HTMLFormElement>){
    event.preventDefault()
    const form=event.currentTarget
    const values=new FormData(form)
    const nota=String(values.get('nota')).trim()
    if(!nota){setFeedback({fields: {nota: 'Escribí una nota.'}, message: ''});return}
    setBusy(true);setFeedback(emptyFeedback)
    try{
      const item=await api.add(id,{nota,tipo:values.get('tipo') as Tipo,fecha:new Date(String(values.get('fecha'))).toISOString()})
      setData(old=>[...(old??[]),item].sort((a,b)=>Date.parse(b.fecha) - Date.parse(a.fecha) || b.id-a.id));form.reset()
    }catch(reason){setFeedback(formFeedback(reason, ['tipo', 'fecha', 'nota']))}
    finally{setBusy(false)}
  }
  return <section className="panel after"><h2>Interacciones</h2>{loadError(error,retry)}
    {!data && !error && <p role="status">Cargando interacciones…</p>}
    {data && (data.length ? <ul>{data.map(item=><li key={item.id}><strong>{label(item.tipo)}</strong> · <time dateTime={item.fecha}>{formatDateTime(item.fecha)}</time>{item.registrada_por && ` · ${item.registrada_por}`}<p className="interaction-note">{item.nota}</p></li>)}</ul> : <p>Aún no hay interacciones.</p>)}
    {canAdd && <form className="grid" onSubmit={submit}><FormField label="Tipo" error={feedback.fields.tipo}><select name="tipo">{options(tipos)}</select></FormField>
      <FormField label="Fecha" error={feedback.fields.fecha}><input name="fecha" type="datetime-local" required/></FormField><FormField label="Nota" error={feedback.fields.nota} wide><textarea name="nota" rows={3} maxLength={2000} required/></FormField>
      <div className="wide">{notice(feedback.message)}<button disabled={busy || !data}>{busy ? 'Registrando…' : 'Registrar interacción'}</button></div>
    </form>}</section>
}

function Metrics() {
  const {data,error,retry}=useData(api.metrics)
  const chart=(title:string,counts:Record<string,number>)=><section className="panel"><h2>{title}</h2><ul className="chart">
    {Object.entries(counts).map(([key,count])=><li key={key}><span>{label(key)}</span><span className="bar"><span style={{width:(data?.total ? count/data.total*100 : 0)+'%'}}/></span><b>{count}</b></li>)}</ul></section>
  return <><h1>Métricas</h1>{loadError(error,retry)}{!data && !error && <p role="status">Cargando métricas…</p>}{data && <>
    <div className="grid summary"><section className="panel"><h2>Total de leads</h2><strong>{data.total}</strong></section>
      <section className="panel"><h2>Tasa de conversión</h2><strong>{data.tasa_conversion}%</strong><p>Leads ganados sobre el total.</p></section></div>
    <div className="grid">{chart('Leads por estado',data.por_estado)}{chart('Leads por fuente',data.por_fuente)}</div></>}</>
}

export default function CRM(){
  const [current,setCurrent]=useState(route)
  const [user,setUser]=useState(getSession)
  useEffect(()=>{
    const sync=()=>{setCurrent(route());setUser(getSession())}
    window.addEventListener('hashchange',sync)
    return ()=>window.removeEventListener('hashchange',sync)
  },[])
  const { path, params } = crmLocation(current)
  const loginPath = path === '/login'
  const destination = loginDestination(params.get('continuar'))
  useEffect(()=>{
    if(!user&&!loginPath)go(loginRoute(current))
    if(user&&loginPath)go(destination)
  },[current, destination, loginPath, user])
  if(!user)return <Login expired={params.get('motivo') === 'sesion'} onLogin={value=>{session(value);setUser(value);go(destination)}}/>
  const returnTo = listReturn(params.get('volver'))
  const admin = user.usuario.rol === 'administrador'
  const match=path.match(/^\/leads\/(\d+)(\/editar)?$/)
  const content=path==='/metricas'
    ? <Metrics/>
    : path==='/kanban'?<Kanban/>:path==='/leads/nuevo'?<Editor admin={admin} returnTo={returnTo}/>
      :match?<LeadPage key={path} id={Number(match[1])} edit={!!match[2]} admin={admin} returnTo={returnTo}/>
      :path==='/leads'?<Listing key={current} params={params}/>
      :<><h1>Página no disponible</h1><BackLink to="/leads"/></>
  return <><header><div className="shell nav"><a className="brand" href="#/leads"><img src={maryDetallesLogo} width="64" height="44" alt="" />Mary Detalles CRM</a>
    <nav aria-label="Menú principal"><a href="#/leads" aria-current={path.startsWith('/leads')?'page':undefined}>Leads</a><a href="#/kanban" aria-current={path==='/kanban'?'page':undefined}>Kanban</a><a href="#/metricas" aria-current={path==='/metricas'?'page':undefined}>Métricas</a></nav>
    <div className="account"><a href="#/gestion">Gestión</a><a href="#/tienda">Tienda</a><span>{user.usuario.username} · {label(user.usuario.rol)}</span><button className="secondary" onClick={()=>{session(null);setCurrent('/login');setUser(null);go('/login')}}>Cerrar sesión</button></div></div></header>
    <main className="shell content">{content}</main></>
}
