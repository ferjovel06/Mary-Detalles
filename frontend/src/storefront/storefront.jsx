import { useEffect, useState } from 'react'
import { browse, customerSession, getCustomerSession, photoSource, rows, useResource } from '../shared/commerce-api'
import CustomerPortal from './customer-portal'
import Contact from './contact'
import { embeddedMap } from '../shared/branch-map'

import { homeCategoryIcons, promotionArt, storefrontArt, storefrontIcons } from './storefront-art'
import './storefront.css'

const root = '#/tienda'
const occasions = ['Cumpleaños', 'Aniversario', 'Día de la Madre', 'Graduación', 'San Valentín']
const categoryCovers = new Map([
  ['regalos', 'regalos'], ['peluches', 'peluches'], ['papelería', 'papeleria'],
  ['arreglos personalizados', 'arreglos'], ['accesorios', 'accesorios'], ['ocasiones especiales', 'ocasiones'],
])
const coverOrder = [...categoryCovers.values()]

function orderedCategories(data) {
  return rows(data).map(category => {
    const cover = categoryCovers.get(category.nombre.trim().toLowerCase())
    return { ...category, cover, order: cover ? coverOrder.indexOf(cover) : coverOrder.length }
  }).sort((first, second) => first.order - second.order)
}
const illustratedOccasions = [
  ['Cumpleaños', 'Cumpleaños', storefrontIcons.birthday],
  ['Aniversario', 'Aniversarios', null],
  ['Día de la Madre', 'Día de la Madre', storefrontIcons.mothersDay],
  ['Graduación', 'Graduaciones', storefrontIcons.graduation],
  ['San Valentín', 'San Valentín', storefrontIcons.valentines],
]
const nav = [
  ['', 'Inicio'], ['/catalogo', 'Catálogo'], ['/categorias', 'Categorías'],
  ['/promociones', 'Promociones'], ['/sucursales', 'Sucursales'],
]
const terms = (filter) => new URLSearchParams(Object.entries(filter).filter(([, value]) => value)).toString()
const link = (path = '', filter = {}) => root + path + (terms(filter) ? '?' + terms(filter) : '')
const money = new Intl.NumberFormat('es-NI', { maximumFractionDigits: 2 })
const choices = (fixed, items, field) => [...new Map([...fixed, ...items.map(item => item[field]).filter(Boolean)].map(value => [value.toLowerCase(), value])).values()]

function Header({ page, customer }) {
  const [expanded, setExpanded] = useState(false)
  return <header className="md-header md-container">
    <a className="md-logo" href={root} aria-label="Mary Detalles, inicio"><img src={storefrontArt.headerArtwork} alt="" /></a>
    <button type="button" className="md-menu" aria-label="Menú" aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>
      <img src={storefrontIcons.menu} alt="" />
    </button>
    <nav className={expanded ? 'md-nav md-nav-open' : 'md-nav'} aria-label="Navegación de la tienda">
      {nav.map(([path, title]) => <a key={path} href={link(path)} aria-current={page === path ? 'page' : undefined}
        onClick={() => setExpanded(false)}>{title}</a>)}
      <a href={link(customer ? '/cuenta' : '/ingresar')} onClick={() => setExpanded(false)}>
        {customer ? 'Mi cuenta' : 'Ingresar'}
      </a>
      {['/categorias', '/promociones', '/sucursales'].includes(page) &&
        <a className="md-categories-mobile-quote" href={link('/cotizar')} onClick={() => setExpanded(false)}>Cotizar</a>}
    </nav>
    <a className="md-button" href={link('/cotizar')} onClick={() => setExpanded(false)}>Cotizar</a>
  </header>
}

function Footer({ branches }) {
  return <footer className="md-footer"><div className="md-container">
    <div className="md-footer-grid">
      <div><h2>Mary Detalles</h2><p>Regalos inolvidables, hechos para ti.</p></div>
      <div><strong>Contacto</strong><p><a href={link('/contacto')}>Contáctanos</a></p></div>
      <div><strong>Visítanos en Nicaragua</strong>
        <p>{branches.length ? branches.map(branch => <a key={branch.id} href={link('/sucursales/' + branch.slug)}>{branch.nombre}</a>)
          : <a href={link('/sucursales')}>Sucursales</a>}</p></div>
      <div><strong>Personal</strong><p><a href="#/gestion">Gestión comercial</a><a href="#/leads">CRM</a></p></div>
    </div>
    <div className="md-footer-bottom"><span>© {new Date().getFullYear()} Mary Detalles.</span>
      <span>Cada detalle cuenta. Cada regalo es especial.</span></div>
  </div></footer>
}

function Hero({ title, subtitle, eyebrow, photo, large, children }) {
  return <section className={'md-hero' + (large ? ' md-hero-large' : '') + (photo ? ' md-hero-with-art' : '')}>
    <div className="md-hero-copy">
      {eyebrow && <p className="md-eyebrow">{eyebrow}</p>}
      <h1>{title}</h1>
      <p>{subtitle}</p>
      {children}
    </div>
    {photo && <div className="md-hero-art"><img src={photoSource(photo)} alt="" /></div>}
  </section>
}

function Price({ value }) {
  return <strong>{value === null || value === undefined || value === '' ? 'Consultar precio' : 'Desde C$ ' + money.format(value)}</strong>
}

function Photo({ url, alt = '' }) {
  const [failed, setFailed] = useState(false)
  return url && !failed ? <img className="md-photo" src={photoSource(url)} alt={alt} loading="lazy" onError={() => setFailed(true)} />
    : <div className="md-photo md-photo-empty"><span>Sin fotografía</span></div>
}

function ProductCard({ product }) {
  return <article className="md-product md-card">
    <a className="md-product-photo" href={link('/producto/' + product.id)} aria-label={'Ver ' + product.nombre}>
      <Photo key={product.fotos?.[0]} url={product.fotos?.[0]} />
    </a>
    <div className="md-product-copy">
      <h3>{product.nombre}</h3>
      {product.sucursal?.nombre && <span className="md-small">{product.sucursal.nombre}</span>}
      <Price value={product.precio_orientativo} />
      <a className="md-button md-outline" href={link('/producto/' + product.id)} aria-label={'Ver detalle de ' + product.nombre}>Ver detalle</a>
    </div>
  </article>
}

function Feedback({ resource, empty, children }) {
  if (resource.loading) return <p className="md-feedback" role="status">Cargando…</p>
  if (resource.error) return <div className="md-feedback md-error" role="alert">
    <p>{resource.error}</p><button type="button" className="md-button md-outline" onClick={resource.reload}>Reintentar</button>
  </div>
  if (empty) return <p className="md-feedback" role="status">{empty}</p>
  return children
}

function Products({ items }) {
  return <div className="md-products">{items.map(product => <ProductCard key={product.id} product={product} />)}</div>
}

function Home() {
  const featured = useResource('productos/?destacado=true')
  const categories = useResource('categorias/')
  const products = rows(featured.data).slice(0, 4)
  const shortcuts = orderedCategories(categories.data)
  return <>
    <Hero large photo={storefrontArt.home} eyebrow="Detalles que enamoran" title="Regalos especiales, momentos inolvidables."
      subtitle="Bienvenida a Mary Detalles. Encuentra regalos únicos y arreglos personalizados para quienes más quieres.">
      <div className="md-actions">
        <a className="md-button" href={link('/catalogo')}>Ver catálogo</a>
        <a className="md-button md-outline" href={link('/cotizar')}>Solicitar cotización</a>
      </div>
    </Hero>
    <section className="md-section md-featured">
      <div className="md-section-heading"><div><h2>Productos destacados</h2><p>Pequeños detalles. Grandes sonrisas.</p></div>
        <a href={link('/catalogo')}>Ver todo el catálogo →</a></div>
      <Feedback resource={featured} empty={!products.length && 'Aún no hay productos destacados.'}>
        <Products items={products} />
        <p className="md-small md-price-note">Precios orientativos en córdobas. El valor final depende de la personalización.</p>
      </Feedback>
    </section>
    {shortcuts.length > 0 && <section className="md-section md-categories-strip">
      <h2>Un detalle para cada ocasión</h2>
      <div className="md-category-grid">{shortcuts.map(category => <a key={category.id} className="md-category-shortcut"
        href={link('/catalogo', { categoria: category.nombre })}>
        <img src={homeCategoryIcons[category.cover] ?? homeCategoryIcons.regalos} alt="" />
        <span>{category.nombre}</span>
      </a>)}</div>
    </section>}
  </>
}

function Catalog({ search, branches }) {
  const filters = Object.fromEntries(new URLSearchParams(search))
  const all = useResource('productos/')
  const categories = useResource('categorias/')
  const active = { q: filters.q, categoria: filters.categoria, ocasion: filters.ocasion, sucursal: filters.sucursal }
  const matched = useResource(terms(active) ? 'productos/?' + terms(active) : null)
  const result = terms(active) ? matched : all
  const available = rows(all.data)
  const results = rows(result.data)
  const [order, setOrder] = useState('recent')
  const [page, setPage] = useState(1)
  const sorted = order === 'recent' ? results : [...results].sort((left, right) => {
    if (order === 'name') return left.nombre.localeCompare(right.nombre, 'es')
    if (left.precio_orientativo === null || right.precio_orientativo === null) {
      return Number(left.precio_orientativo === null) - Number(right.precio_orientativo === null)
    }
    return order === 'lower'
      ? Number(left.precio_orientativo) - Number(right.precio_orientativo)
      : Number(right.precio_orientativo) - Number(left.precio_orientativo)
  })
  const pageCount = Math.ceil(sorted.length / 8)
  const current = Math.min(page, Math.max(1, pageCount))
  const visible = sorted.slice((current - 1) * 8, current * 8)

  function filter(event) {
    event.preventDefault()
    window.location.hash = link('/catalogo', Object.fromEntries(new FormData(event.currentTarget)))
  }

  return <>
    <Hero photo={storefrontArt.catalog} title="Nuestro catálogo" subtitle="Encuentra el detalle perfecto para cada ocasión" />
    <div className="md-catalog md-section">
      <form className="md-filters md-card" id="catalog-filters" onSubmit={filter}>
        <h2>Filtrar por</h2>
        <div className="md-filter-content">
          <fieldset><legend>Categoría</legend>
            {rows(categories.data).map(category => category.nombre).map(item => <label className="md-check" key={item}>
              <input type="radio" name="categoria" value={item} defaultChecked={active.categoria === item} /> {item}
            </label>)}
          </fieldset>
          <fieldset><legend>Ocasión</legend>
            {choices(occasions, available, 'ocasion').map(item => <label className="md-check" key={item}>
              <input type="radio" name="ocasion" value={item} defaultChecked={active.ocasion === item} /> {item}
            </label>)}
          </fieldset>
          <label>Sucursal<select name="sucursal" defaultValue={active.sucursal || ''}>
            <option value="">Todas las sucursales</option>
            {branches.map(branch => <option key={branch.id} value={branch.slug}>{branch.nombre}</option>)}
          </select></label>
          <button className="md-button">Aplicar filtros</button>
          <a className="md-clear" href={link('/catalogo')}>Limpiar filtros</a>
        </div>
      </form>
      <section aria-label="Resultados del catálogo">
        <div className="md-toolbar">
          <input form="catalog-filters" type="search" aria-label="Buscar producto" name="q" maxLength="180"
            placeholder="Buscar producto…" defaultValue={active.q || ''} />
          <p role="status">{visible.length ? 'Mostrando ' + visible.length + ' de ' + sorted.length + ' productos' : ''}</p>
          <select value={order} aria-label="Ordenar productos" onChange={event => { setOrder(event.target.value); setPage(1) }}>
            <option value="recent">Ordenar por: Relevancia</option><option value="name">Nombre</option>
            <option value="lower">Menor precio</option><option value="higher">Mayor precio</option>
          </select>
        </div>
        {result.loading ? <p className="md-feedback" role="status">Cargando…</p> : (
          visible.length > 0 ? <>
            <Products items={visible} />
            {pageCount > 1 && <nav className="md-pagination" aria-label="Páginas del catálogo">
              <button type="button" className="md-button md-outline" disabled={current === 1} onClick={() => setPage(current - 1)}>Anterior</button>
              <span aria-live="polite">{current} de {pageCount}</span>
              <button type="button" className="md-button md-outline" disabled={current === pageCount} onClick={() => setPage(current + 1)}>Siguiente</button>
            </nav>}
          </> : <p className="md-feedback" role="status">No hay productos con estos filtros.</p>
        )}
        <p className="md-small">Precios orientativos en córdobas. El valor final depende de la personalización.</p>
      </section>
    </div>
  </>
}

function Categories() {
  const categories = useResource('categorias/')
  const cards = orderedCategories(categories.data)
  return <div className="md-categories-page">
    <Hero title={<><span className="md-categories-desktop-title">Encuentra el detalle ideal</span>
      <span className="md-categories-mobile-title">Categorías y ocasiones</span></>}
      subtitle="Explora nuestras categorías y descubre regalos especiales para cada ocasión."
      photo={storefrontArt.categoryArtwork} />
    <section className="md-section">
      <h2 className="md-categories-heading"><img src={storefrontIcons.gift} alt="" />Nuestras categorías</h2>
      <Feedback resource={categories} empty={!cards.length && 'Todavía no hay categorías publicadas.'}>
        <div className="md-category-grid">{cards.map(category => <a className="md-category-card md-card" key={category.id}
          href={link('/catalogo', { categoria: category.nombre })} aria-label={'Explorar ' + category.nombre}>
          {category.cover ? <div className="md-category-cover" data-cover={category.cover}>
            <img src={storefrontArt.categoryArtwork} alt="" />
          </div> : <Photo />}
          <div className="md-category-card-copy"><h3>{category.nombre}</h3>
            {category.descripcion && <p>{category.descripcion}</p>}
            <span className="md-button md-outline" aria-hidden="true">Explorar →</span>
          </div>
        </a>)}</div>
      </Feedback>
    </section>
    <section className="md-section md-occasion-section">
      <h2 className="md-categories-heading"><img src={storefrontIcons.calendar} alt="" />Ocasiones especiales</h2>
      <div className="md-occasion-grid">
        {illustratedOccasions.map(([occasion, title, icon]) => <article className="md-occasion-card md-card" key={occasion}>
          {icon ? <img src={icon} alt="" /> : <div className="md-anniversary-icon" aria-hidden="true">
            <img src={storefrontIcons.anniversaryLeft} alt="" /><img src={storefrontIcons.anniversaryRight} alt="" />
          </div>}
          <div><h3>{title}</h3>
            <a className="md-button md-outline" aria-label={'Explorar ' + title} href={link('/catalogo', { ocasion: occasion })}>Explorar →</a>
          </div>
        </article>)}
    </div></section>
  </div>
}

const demonstrationPhone = '50500000000'
const telephoneDigits = branch => branch?.telefono?.replace(/\D/g, '') || ''

function whatsapp(branch, message) {
  const digits = telephoneDigits(branch)
  if (digits.length < 8 || digits.length > 15) return ''
  const phone = digits.length === 8 ? '505' + digits : digits
  if (phone === demonstrationPhone) return ''
  return 'https://wa.me/' + phone + '?text=' + encodeURIComponent(message)
}

function WhatsApp({ branch, message, children }) {
  const destination = whatsapp(branch, message)
  return destination ? <a className="md-button md-outline" href={destination} target="_blank" rel="noreferrer">{children}</a>
    : null
}

function Detail({ id }) {
  const isDemo = String(id).startsWith('demo-')
  const resource = useResource(isDemo ? null : 'productos/' + id + '/')
  const product = resource.data
  const related = useResource(product && !isDemo ? 'productos/?' + terms({ categoria: product.categoria }) : null)
  const [photo, setPhoto] = useState(0)
  const [message, setMessage] = useState('')
  const photos = product?.fotos

  if (!isDemo && resource.loading) return <p className="md-feedback" role="status">Cargando…</p>
  if (!product) return <p className="md-feedback" role="status">Producto no encontrado.</p>

  return <>
    <div className="md-breadcrumb"><a href={link('/catalogo')}>Catálogo</a><span>›</span>
      <a href={link('/catalogo', { categoria: product.categoria })}>{product.categoria}</a><span>›</span><span>{product.nombre}</span></div>
    <section className="md-detail">
      <div className="md-gallery">
        {!!photos.length && <div className="md-thumbnails">{photos.map((url, index) =>
          <button type="button" key={index} aria-label={'Ver foto ' + (index + 1)} aria-pressed={photo === index} onClick={() => setPhoto(index)}>
            <Photo key={url} url={url} />
          </button>)}</div>}
        <div className="md-gallery-main"><Photo key={photos[photo]} url={photos[photo]} alt={product.nombre + ', foto ' + (photo + 1)} /></div>
      </div>
      <div className="md-detail-copy">
        <h1>{product.nombre}</h1><div className="md-detail-price"><Price value={product.precio_orientativo} /><span className="md-small">Precio orientativo</span></div>
        {product.sucursal?.nombre && <p><strong>Sucursal:</strong> {product.sucursal.nombre}</p>}
        <p>{product.descripcion}</p>
        <div className="md-personalize"><h2>Personaliza tu detalle</h2>
          {product.personalizacion && <p>{product.personalizacion}</p>}
          <label>Mensaje para tarjeta (opcional)
            <textarea placeholder="Escribe un mensaje especial…" value={message} maxLength={1000} onChange={event => setMessage(event.target.value)} />
          </label>
          <div className="md-actions">
            <a className="md-button" href={link('/cotizar', { producto: product.id, sucursal: product.sucursal?.slug, mensaje: message })}>Solicitar cotización</a>
            <WhatsApp branch={product.sucursal} message={'Hola, Mary Detalles. ¿Está disponible ' + product.nombre + ' en ' + product.sucursal?.nombre + '?'}>
              Consultar disponibilidad
            </WhatsApp>
          </div>
          <p className="md-small">Disponibilidad y precio final sujetos a confirmación.</p>
        </div>
      </div>
    </section>
    {rows(related.data).some(item => item.id !== product.id) && <section className="md-section"><h2>Productos relacionados</h2>
      <Products items={rows(related.data).filter(item => item.id !== product.id).slice(0, 4)} />
    </section>}
  </>
}

const promotionDesigns = new Map([
  ['Peluches seleccionados', [promotionArt.promoBear, '−10%']],
  ['Arreglos especiales', [promotionArt.promoFlowers, '2×1']],
  ['Personalizados con amor', [promotionArt.promoPersonalized, '−15%']],
])

function Promotions() {
  const promotions = useResource('promociones/')
  const offers = rows(promotions.data)
  return <div className="md-promotions-page md-illustrated-page">
    <Hero eyebrow="Promociones" title="Detalles que sorprenden"
      photo={storefrontArt.storefrontArtwork} subtitle="Descubre nuestras promociones en regalos y detalles personalizados." />
    <h1 className="md-overview-mobile-title">Promociones</h1>
    <section className="md-section">
      <h2 className="md-promotion-section-title">Promociones vigentes</h2>
      <Feedback resource={promotions} empty={!offers.length && 'No hay promociones publicadas.'}>
        <div className="md-promotion-grid">{offers.map(offer => {
          const [cover, benefit] = (offer.demostrativa && promotionDesigns.get(offer.titulo)) || []
          return <article key={offer.id} className="md-card md-promotion-card">
            {cover && <div className="md-promotion-art">
              <img src={cover} width="1024" height="512" alt="" />
              <span className="md-promotion-badge">{benefit}</span>
            </div>}
            <div className="md-promotion-copy">
              <h3>{offer.titulo}</h3>
              {benefit && <strong className="md-promotion-mobile-benefit">{benefit}</strong>}
              <p>{offer.descripcion}</p>
              <small>Vigencia: {formatOfferDate(offer.inicio, offer.fin)}</small>
              <a className="md-button md-outline" href={link('/cotizar', {
                mensaje: 'Consulta sobre la promoción: ' + offer.titulo,
              })}>Consultar promoción</a>
            </div>
          </article>
        })}</div>
      </Feedback>
      {!!offers.length && <p className="md-promotion-note">Sujetas a disponibilidad. Consultá las condiciones antes de cotizar.</p>}
    </section>
  </div>
}

function formatOfferDate(start, end) {
  const date = new Intl.DateTimeFormat('es-NI', { day: '2-digit', month: 'short', year: 'numeric', timeZone: 'UTC' })
  return date.formatRange(new Date(start), new Date(end))
}

function BranchInfo({ branch, overview = false }) {
  const fields = [
    ['Dirección', branch.direccion, storefrontIcons.branchAddress],
    ['Horario', branch.horario, storefrontIcons.branchHours],
    ['Teléfono', telephoneDigits(branch) === demonstrationPhone ? '' : branch.telefono, storefrontIcons.branchPhone],
  ].filter(([, value]) => value)
  const branchHref = link('/sucursales/' + branch.slug)
  const city = branch.nombre.replace(/^Mary Detalles\s+/i, '')
  const message = 'Hola, Mary Detalles. Quisiera información sobre la sucursal de ' + city + '.'
  const destination = whatsapp(branch, message)
  return <div className="md-branch-info">
    <h2>{overview ? <a className="md-branch-name" href={branchHref}>{city}</a>
      : 'Información de la sucursal'}</h2>
    <dl>{fields.map(([label, value, icon]) => <div key={label}>
      <dt>{overview && <img src={icon} alt="" />}{label}</dt>
      <dd>{value}</dd>
    </div>)}</dl>
    {overview ? <div className="md-branch-overview-actions">
      {destination
        ? <a className="md-button md-branch-whatsapp" href={destination} target="_blank" rel="noreferrer">Consultar por WhatsApp</a>
        : <a className="md-button md-branch-whatsapp" href={link('/cotizar', { sucursal: branch.slug })}>Consultar sucursal</a>}
      <a className="md-button md-branch-mobile-detail" href={branchHref}>Ver sucursal</a>
    </div> :
    <div className="md-actions">
      <WhatsApp branch={branch} message={message}>Consultar por WhatsApp</WhatsApp>
      <a className="md-button" href={link('/catalogo', { sucursal: branch.slug })}>Ver catálogo de esta sucursal</a>
    </div>}
  </div>
}

function Branches({ resource, slug }) {
  const branches = rows(resource.data)
  const branch = branches.find(item => item.slug === slug)
  if (slug && branch) {
    const parsed = URL.canParse(branch.mapa_url) ? new URL(branch.mapa_url) : null
    const map = parsed && ['https:', 'http:'].includes(parsed.protocol) ? parsed.href : ''
    const embed = embeddedMap(map)
    return <>
      <Hero title={'Nuestra sucursal en ' + branch.nombre}
        subtitle="Consulta la información de la sucursal antes de visitarnos." />
      <section className="md-section md-branch-detail">
        <Photo url={branch.foto_url} alt={'Foto de referencia de la sucursal ' + branch.nombre} />
        <div className="md-card"><BranchInfo branch={branch} /></div>
      </section>
      {map && <section className="md-section md-map md-card" aria-label="Ubicación en mapa"><div>
        <h2>Ubicación en mapa</h2>
        {embed && <iframe title={'Mapa de la sucursal ' + branch.nombre} src={embed}
          loading="lazy" referrerPolicy="no-referrer" sandbox="allow-scripts allow-same-origin allow-popups" />}
        <a className="md-button md-outline" href={map} target="_blank" rel="noreferrer">Abrir mapa ↗</a>
      </div></section>}
    </>
  }
  return <div className="md-branches-page md-illustrated-page">
    <Hero title="Visítanos en nuestras sucursales" photo={storefrontArt.storefrontArtwork}
      subtitle={<>Te esperamos para ayudarte a encontrar el detalle perfecto.<br />Confirma los datos de tu sucursal antes de visitarnos.</>} />
    <h1 className="md-overview-mobile-title">Nuestras sucursales</h1>
    <section className="md-section">
      <div className="md-branch-section-heading">
        <h2>Nuestras sucursales en Nicaragua</h2>
      </div>
      <Feedback resource={resource} empty={(slug && 'No encontramos esta sucursal.') || (!branches.length && 'Aún no hay sucursales disponibles.')}>
        <div className="md-branch-list">{branches.map(item => <article className="md-card" key={item.id}>
          <div className="md-branch-card-photo">
            <Photo key={item.foto_url} url={item.foto_url} alt={'Foto de referencia de la sucursal ' + item.nombre} />
          </div>
          <BranchInfo branch={item} overview />
        </article>)}</div>
      </Feedback>
      {slug && <a href={link('/sucursales')}>Ver todas las sucursales</a>}
    </section>
  </div>
}

function QuoteForm({ products, branches, filters, customer }) {
  const initialProduct = products.find(product => String(product.id) === filters.producto)
  const initialBranch = branches.find(branch => branch.slug === filters.sucursal)
  const [branchId, setBranchId] = useState(String(initialProduct?.sucursal?.id ?? initialBranch?.id ?? ''))
  const [productId, setProductId] = useState(String(initialProduct?.id ?? ''))
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const available = products.filter(item => !branchId || String(item.sucursal?.id) === branchId)

  function selectProduct(id) {
    setProductId(id)
    const product = products.find(item => String(item.id) === id)
    if (product?.sucursal?.id) setBranchId(String(product.sucursal.id))
  }

  async function submit(event) {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    const description = fields.detalles.trim()
    const phone = fields.telefono.trim()
    const digits = phone.replace(/\D/g, '')
    if (!description || !/^\+?[0-9][0-9 ()-]*$/.test(phone) || digits.length < 8 || digits.length > 15) {
      setError('Ingresá un teléfono válido y los detalles de personalización.')
      return
    }
    const detalles = [
      description,
      fields.correo && 'Correo: ' + fields.correo,
    ].filter(Boolean).join('\n')
    setError('')
    setBusy(true)
    try {
      setResult(await browse('cotizaciones/', { method: 'POST', customer: Boolean(customer), data: {
        nombre: fields.nombre.trim(), telefono: phone,
        sucursal: Number(branchId), producto: Number(productId), detalles,
      } }))
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  if (result) return <section className="md-card md-confirmation" role="status">
    <h2>Solicitud recibida</h2>
    <p>Tu número de solicitud es <strong>#{result.id}</strong>. El equipo de Mary Detalles se comunicará contigo para darle seguimiento.</p>
    {customer && <p><a href={link('/cuenta')}>Ver mis cotizaciones</a></p>}
    <a className="md-button" href={link('/catalogo')}>Volver al catálogo</a>
  </section>
  return <form className="md-card md-form md-quote-form" onSubmit={submit}
    style={{ '--quote-dropdown': 'url("' + storefrontIcons.dropdown + '")' }}>
    <h2>Completa tu solicitud</h2>
    <div className="md-form-grid">
      <label>Nombre completo<input name="nombre" autoComplete="name" placeholder="Escribe tu nombre completo" required maxLength={120} defaultValue={customer?.nombre} /></label>
      <label>Teléfono / WhatsApp<input name="telefono" type="tel" autoComplete="tel" placeholder="Tu número de contacto" required maxLength={25} defaultValue={customer?.telefono} /></label>
      <label>Correo electrónico (opcional)<input name="correo" type="email" autoComplete="email" placeholder="Tu correo electrónico" maxLength={254} defaultValue={customer?.correo} /></label>
      <label>Sucursal de preferencia<select name="sucursal" value={branchId} required onChange={event => {
        setBranchId(event.target.value)
        setProductId('')
      }}><option value="">Selecciona una sucursal</option>
      {branches.map(branch => <option key={branch.id} value={branch.id}>{branch.nombre}</option>)}</select></label>
      <label className="md-wide">Producto de interés<select name="producto" required value={productId} onChange={event => selectProduct(event.target.value)}>
        <option value="">Selecciona un producto</option>{available.map(product => <option key={product.id} value={product.id}>
          {product.nombre}{!branchId && product.sucursal?.nombre ? ' · ' + product.sucursal.nombre : ''}</option>)}
      </select></label>
      <label className="md-wide">Detalles de personalización<textarea name="detalles" required maxLength={1650} placeholder="Cuéntanos la ocasión, colores, cantidad y el mensaje que te gustaría incluir…"
        defaultValue={filters.mensaje || ''} /></label>
    </div>
    {error && <p className="md-feedback md-error" role="alert">{error}</p>}
    <button className="md-button md-quote-submit" disabled={busy}>{busy ? 'Enviando…' : 'Enviar solicitud'}</button>
    <p className="md-small">El equipo de Mary Detalles se comunicará contigo para dar seguimiento a tu solicitud.</p>
  </form>
}

function Quote({ resource, search, customer }) {
  const filters = Object.fromEntries(new URLSearchParams(search))
  const products = useResource('productos/')
  const branches = rows(resource.data)
  const items = rows(products.data)
  return <div className="md-quote-page">
    <Hero photo={storefrontArt.quote} title="Solicita tu cotización" subtitle="Cuéntanos qué detalle necesitas y prepararemos una propuesta personalizada para ti." />
    <div className="md-section md-quote">
      <aside className="md-quote-aside">
        <div className="md-quote-photo"><img src={storefrontArt.quote} alt="Peluche, taza y regalo personalizado de Mary Detalles" /></div>
        <div className="md-personalize md-quote-benefits"><h2>¿Por qué cotizar con nosotros?</h2>
          <ul>{['Atención personalizada', 'Detalles a tu medida', 'Seguimiento de tu solicitud'].map(benefit =>
            <li key={benefit}><img src={storefrontIcons.quoteBenefit} alt="" />{benefit}</li>)}</ul>
        </div>
      </aside>
      <Feedback resource={resource} empty={!branches.length && 'Aún no hay sucursales disponibles para cotizar.'}>
        <Feedback resource={products} empty={!items.length && 'Aún no hay productos disponibles para cotizar.'}>
          <QuoteForm products={items} branches={branches} filters={filters} customer={customer} />
        </Feedback>
      </Feedback>
    </div>
  </div>
}

export default function Storefront({ path, search }) {
  const branches = useResource('sucursales/')
  const [customer, setCustomer] = useState(getCustomerSession)
  useEffect(() => {
    const expired = () => setCustomer(null)
    window.addEventListener('customer-session-ended', expired)
    return () => window.removeEventListener('customer-session-ended', expired)
  }, [])

  function updateCustomer(value) {
    customerSession(value)
    setCustomer(value)
  }
  const page = path.replace(/^\/tienda(?=\/|$)/, '').replace(/\/$/, '')
  const product = page.match(/^\/producto\/(\d+|demo-\d+)$/)
  const branch = page.match(/^\/sucursales\/([\w-]+)$/)
  let content
  if (product) content = <Detail key={product[1]} id={product[1]} />
  else if (branch) content = <Branches resource={branches} slug={branch[1]} />
  else if (page === '/catalogo') content = <Catalog key={search} search={search} branches={rows(branches.data)} />
  else if (page === '/categorias') content = <Categories />
  else if (page === '/promociones') content = <Promotions />
  else if (page === '/sucursales') content = <Branches resource={branches} />
  else if (page === '/contacto') {
    const items = rows(branches.data)
    const channel = items.map(item => whatsapp(item, 'Hola, Mary Detalles. Quisiera hacer una consulta.')).find(Boolean)
    const contactPhone = channel && new URL(channel).pathname.slice(1)
    content = <Contact resource={branches} branches={items} whatsapp={channel}
      phone={contactPhone && 'tel:+' + contactPhone} Hero={Hero} Photo={Photo} Feedback={Feedback} />
  }
  else if (page === '/cotizar') content = <Quote key={search} resource={branches} search={search} customer={customer?.cliente} />
  else if (['/cuenta', '/ingresar', '/registro'].includes(page)) {
    content = <CustomerPortal page={page} session={customer} update={updateCustomer} />
  }
  else if (!page) content = <Home />
  else content = <section className="md-section"><h1>Página no disponible</h1><a href={root}>Volver al inicio</a></section>

  const overview = ['/categorias', '/promociones', '/sucursales'].includes(page)
  return <div className={'md md-storefront' + (overview ? ' md-storefront-categories' : '')}>
    <Header page={product ? '/catalogo' : branch ? '/sucursales' : page} customer={customer} />
    <main className="md-container md-main">{content}</main>
    <Footer branches={rows(branches.data)} />
  </div>
}
