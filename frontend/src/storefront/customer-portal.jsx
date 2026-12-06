import { useId, useState } from 'react'
import { browse, customerApi, getCustomerSession, rows, useResource } from '../shared/commerce-api'
import loginArt from '../assets/contacto/ingreso.png'
import registerArt from '../assets/contacto/registro.png'
import accountIcon from '../assets/contacto/usuario.svg'
import nameIcon from '../assets/contacto/nombre.svg'
import emailIcon from '../assets/contacto/correo.svg'
import phoneIcon from '../assets/contacto/telefono.svg'
import passwordIcon from '../assets/contacto/clave.svg'
import eyeIcon from '../assets/contacto/ver-clave.svg'
import './public-forms.css'

const account = '#/tienda/cuenta'
const login = '#/tienda/ingresar'
const signup = '#/tienda/registro'

const rememberedEmail = 'mary-detalles-last-email'

function AccessField({ label, icon, password = false, ...input }) {
  const [visible, setVisible] = useState(false)
  const id = useId()
  return <div className="md-access-field">
    <label htmlFor={id}>{label}</label>
    <span className="md-access-input">
      <img src={icon} alt="" />
      <input {...input} id={id} type={password ? (visible ? 'text' : 'password') : input.type} />
      {password && <button type="button" className="md-password-toggle" aria-pressed={visible}
        aria-label={visible ? 'Ocultar ' + label.toLowerCase() : 'Mostrar ' + label.toLowerCase()}
        onClick={() => setVisible(value => !value)}><img src={eyeIcon} alt="" /></button>}
    </span>
  </div>
}

function CustomerAccess({ register, update }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const savedEmail = register ? '' : localStorage.getItem(rememberedEmail) || ''

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    if (register && fields.confirmacion !== fields.password) {
      setError('Las contraseñas deben coincidir.')
      return
    }
    setError('')
    setBusy(true)
    const data = { correo: fields.correo, password: fields.password }
    if (register) Object.assign(data, { nombre: fields.nombre, telefono: fields.telefono })
    try {
      update(await browse(register ? 'clientes/registro/' : 'clientes/sesion/', { method: 'POST', data }))
      if (!register) {
        if (fields.recordar) localStorage.setItem(rememberedEmail, fields.correo)
        else localStorage.removeItem(rememberedEmail)
      }
      window.location.hash = account
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className={'md-customer-access' + (register ? ' md-customer-register' : '')}>
    <div className="md-access-art">
      {register && <div className="md-access-presentation">
        <h2>Crea tu cuenta<br />en Mary Detalles</h2>
        <p>Guarda tus solicitudes, recibe novedades y promociones especiales.</p>
      </div>}
      <img src={register ? registerArt : loginArt} alt="" />
    </div>
    <form className="md-card md-form md-access-form" onSubmit={submit}>
      <h1><img src={accountIcon} alt="" />{register ? 'Regístrate' : 'Inicia sesión'}</h1>
      {!register && <p className="md-access-description">Accede a tu cuenta y gestiona tus solicitudes, cotizaciones y más.</p>}
      <div className="md-access-fields">
        {register && <AccessField label="Nombre completo *" icon={nameIcon} name="nombre" autoComplete="name"
          placeholder="Escribe tu nombre" required maxLength={120} />}
        <AccessField label="Correo electrónico *" icon={emailIcon} name="correo" type="email" autoComplete="username"
          placeholder="Tu correo electrónico" defaultValue={savedEmail} required maxLength={254} />
        {register && <AccessField label="Teléfono / WhatsApp (opcional)" icon={phoneIcon} name="telefono"
          type="tel" autoComplete="tel" placeholder="Número de contacto" maxLength={25} />}
        <AccessField label="Contraseña *" icon={passwordIcon} name="password" password required maxLength={128}
          placeholder={register ? 'Crea una contraseña' : 'Ingresa tu contraseña'}
          autoComplete={register ? 'new-password' : 'current-password'} />
        {register && <AccessField label="Confirmar contraseña *" icon={passwordIcon} name="confirmacion"
          password autoComplete="new-password" placeholder="Repite tu contraseña" required maxLength={128} />}
      </div>
      {!register && <div className="md-access-options">
        <label><input name="recordar" type="checkbox" defaultChecked={Boolean(savedEmail)} /> Recordar mi correo</label>
        <a href="#/tienda/contacto">¿Olvidaste tu contraseña?</a>
      </div>}
      {error && <p className="md-error" role="alert">{error}</p>}
      <button className="md-button md-access-submit" disabled={busy}>
        {busy ? 'Enviando…' : register ? 'Crear cuenta' : 'Iniciar sesión'}
      </button>
      <p className="md-access-switch">{register ? '¿Ya tienes una cuenta?' : '¿Aún no tienes una cuenta?'}
        {' '}<a href={register ? login : signup}>{register ? 'Inicia sesión' : 'Regístrate'}</a>
      </p>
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
