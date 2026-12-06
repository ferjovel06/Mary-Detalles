import { useState } from 'react'
import { browse } from '../shared/commerce-api'
import artwork from '../assets/contacto/contacto.png'
import whatsappIcon from '../assets/contacto/whatsapp.svg'
import callIcon from '../assets/contacto/llamada.svg'
import mailIcon from '../assets/contacto/correo-contacto.svg'
import arrow from '../assets/contacto/flecha.svg'
import location from '../assets/contacto/sucursales.svg'
import { storefrontIcons } from './storefront-art'
import './public-forms.css'

function ContactForm() {
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState(null)

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    const form = event.currentTarget
    const data = Object.fromEntries(new FormData(form))
    setBusy(true)
    setFeedback(null)
    try {
      await browse('contacto/', { method: 'POST', data })
      form.reset()
      setFeedback({ message: 'Recibimos tu mensaje. Te responderemos por correo.' })
    } catch (error) {
      setFeedback({ error: true, message: error.message })
    } finally {
      setBusy(false)
    }
  }

  return <form className="md-card md-form md-contact-form" onSubmit={submit}>
    <h2>Envíanos un mensaje</h2>
    <label>Nombre completo *<input id="contact-name" name="nombre" autoComplete="name" required maxLength={120} placeholder="Escribe tu nombre" /></label>
    <label>Correo electrónico *<input name="correo" type="email" autoComplete="email" required maxLength={254} placeholder="Tu correo electrónico" /></label>
    <label>Mensaje *<textarea name="mensaje" required maxLength={2000} rows={3}
      placeholder="Cuéntanos en qué podemos ayudarte." /></label>
    {feedback && <p className={feedback.error ? 'md-error' : undefined} role={feedback.error ? 'alert' : 'status'}>{feedback.message}</p>}
    <button className="md-button" disabled={busy}>{busy ? 'Enviando…' : 'Enviar mensaje'}</button>
  </form>
}

function ContactChannels({ whatsapp, phone }) {
  const channels = [
    [whatsappIcon, 'WhatsApp', 'Escríbenos y recibe atención personalizada.', whatsapp, true],
    [callIcon, 'Llámanos', 'Con gusto te atendemos.', phone],
    [mailIcon, 'Correo electrónico', 'Envíanos tus consultas.'],
  ]

  return <aside className="md-contact-channels" aria-label="Canales de atención">
    {channels.map(([icon, title, description, href, external]) => {
      const content = <><img src={icon} alt="" /><span><strong>{title}</strong><small>{description}</small></span><img src={arrow} alt="" /></>
      if (href) return <a key={title} className="md-contact-channel" href={href}
        target={external ? '_blank' : undefined} rel={external ? 'noreferrer' : undefined}>{content}</a>
      if (icon === mailIcon) return <button key={title} className="md-contact-channel" type="button"
        onClick={() => document.getElementById('contact-name')?.focus()}>{content}</button>
      return <a key={title} className="md-contact-channel" href="#/tienda/sucursales">{content}</a>
    })}
  </aside>
}

function ContactBranch({ branch, Photo }) {
  const city = branch.nombre.replace(/^Mary Detalles\s+/i, '')
  const fields = [
    ['Dirección', branch.direccion, storefrontIcons.branchAddress],
    ['Horario', branch.horario, storefrontIcons.branchHours],
    ['Teléfono', branch.telefono?.replace(/\D/g, '') === '50500000000' ? '' : branch.telefono, storefrontIcons.branchPhone],
  ]
  return <article className="md-card md-contact-branch">
    <Photo url={branch.foto_url} alt={'Sucursal de ' + city} />
    <div>
      <h3>{city}</h3>
      <dl>{fields.filter(([, value]) => value).map(([label, value, icon]) => <div key={label}>
        <dt><img src={icon} alt="" /><span className="md-contact-visually-hidden">{label}</span></dt><dd>{value}</dd>
      </div>)}</dl>
      <a className="md-button md-outline" href={'#/tienda/sucursales/' + branch.slug}>Ver sucursal <span aria-hidden="true">→</span></a>
    </div>
  </article>
}

export default function Contact({ resource, branches, whatsapp, phone, Hero, Photo, Feedback }) {
  return <div className="md-contact-page">
    <Hero title="Contáctanos" subtitle="Estamos aquí para ayudarte. Escríbenos, llámanos o visítanos en nuestras sucursales." photo={artwork} />
    <section className="md-contact-grid">
      <ContactChannels whatsapp={whatsapp} phone={phone} />
      <ContactForm />
    </section>
    <section className="md-section md-contact-branches">
      <h2><img src={location} alt="" />Nuestras sucursales</h2>
      <Feedback resource={resource} empty={!branches.length && 'Aún no hay sucursales disponibles.'}>
        <div className="md-branch-list">{branches.map(branch => <ContactBranch key={branch.id} branch={branch} Photo={Photo} />)}</div>
      </Feedback>
    </section>
  </div>
}
