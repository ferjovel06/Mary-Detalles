import { useState } from 'react'
import { browse, customerApi, getCustomerSession, rows, useResource } from '../shared/commerce-api'

const account = '#/tienda/cuenta'
const login = '#/tienda/ingresar'
const signup = '#/tienda/registro'

function CustomerAccess({ register, update }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    if (register && fields.confirmacion !== fields.password) {
      setError('Las contraseñas deben coincidir.')
      setBusy(false)
      return
    }
    const data = { correo: fields.correo, password: fields.password }
    if (register) Object.assign(data, { nombre: fields.nombre, telefono: fields.telefono })
    try {
      update(await browse(register ? 'clientes/registro/' : 'clientes/sesion/', { method: 'POST', data }))
      window.location.hash = account
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className="md-section md-customer-auth">
    <h1>{register ? 'Creá tu cuenta' : 'Ingresá a tu cuenta'}</h1>
    <form className="md-card md-form" onSubmit={submit}>
      {register && <label>Nombre<input name="nombre" autoComplete="name" required maxLength={120} /></label>}
      <label>Correo<input name="correo" type="email" autoComplete="username" required maxLength={254} /></label>
      {register && <label>Teléfono (opcional)<input name="telefono" type="tel" autoComplete="tel" maxLength={25} /></label>}
      <label>Contraseña<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'}
        required maxLength={128} /></label>
      {register && <label>Confirmá la contraseña<input name="confirmacion" type="password" autoComplete="new-password"
        required maxLength={128} /></label>}
      {error && <p className="md-error" role="alert">{error}</p>}
      <div className="md-actions"><button className="md-button" disabled={busy}>
        {register ? 'Crear cuenta' : 'Iniciar sesión'}
      </button><a href={register ? login : signup}>{register ? 'Ya tengo cuenta' : 'Crear una cuenta'}</a></div>
    </form>
  </section>
}

const states = { pendiente: 'Pendiente', en_atencion: 'En atención', finalizada: 'Finalizada' }
const dates = new Intl.DateTimeFormat('es-NI', { dateStyle: 'medium' })

function ProfileForm({ session, profile, update }) {
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState(null)

  async function submit(event) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    setBusy(true)
    setNotice(null)
    try {
      const data = { nombre: fields.get('nombre'), telefono: fields.get('telefono') }
      const cliente = await customerApi('perfil/', { method: 'PATCH', data })
      if (getCustomerSession()?.access === session.access) update({ ...session, cliente })
      setNotice({ text: 'Perfil guardado.' })
    } catch (problem) {
      setNotice({ error: true, text: problem.message })
    } finally {
      setBusy(false)
    }
  }

  return <form className="md-card md-form" onSubmit={submit}>
    <h2>Mis datos</h2>
    <label>Nombre<input name="nombre" autoComplete="name" defaultValue={profile.nombre} required maxLength={120} /></label>
    <label>Correo<input type="email" value={profile.correo} readOnly /></label>
    <label>Teléfono (opcional)<input name="telefono" type="tel" autoComplete="tel" defaultValue={profile.telefono} maxLength={25} /></label>
    {notice && <p role={notice.error ? 'alert' : 'status'}>{notice.text}</p>}
    <div className="md-actions"><button className="md-button" disabled={busy}>Guardar cambios</button></div>
  </form>
}

function CustomerAccount({ session, update }) {
  const profile = useResource('perfil/', customerApi)
  const quotes = useResource('cotizaciones/', customerApi)
  const list = rows(quotes.data)
  return <section className="md-section">
    <div className="md-section-heading">
      <h1>Mi cuenta</h1>
      <button className="md-button md-outline" type="button" onClick={() => update(null)}>Cerrar sesión</button>
    </div>
    <div className="md-form-grid">
      {profile.loading && <p role="status">Cargando perfil…</p>}
      {profile.error && <p role="alert">{profile.error}</p>}
      {profile.data && <ProfileForm session={session} profile={profile.data} update={update} />}
      <section className="md-card md-form">
        <h2>Mis cotizaciones</h2>
        {quotes.loading && <p role="status">Cargando cotizaciones…</p>}
        {quotes.error && <p role="alert">{quotes.error}</p>}
        {quotes.data && !list.length && <p>Todavía no tenés cotizaciones en esta cuenta.</p>}
        {!!list.length && <ul>{list.map(quote => <li key={quote.id}>
          <strong>#{quote.id} · {quote.producto}</strong><br />
          {quote.sucursal} · {states[quote.estado]} · {dates.format(new Date(quote.creada_en))}
        </li>)}</ul>}
        <div><a href="#/tienda/cotizar">Solicitar una cotización</a></div>
      </section>
    </div>
  </section>
}

export default function CustomerPortal({ page, session, update }) {
  if (session) return <CustomerAccount key={session.cliente.correo} session={session} update={update} />
  return <CustomerAccess key={page} register={page === '/registro'} update={update} />
}
