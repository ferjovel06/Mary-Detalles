import { useEffect, useState } from 'react'
import { getStaffSession, staffSession } from './api'
import StaffCategories from './staff-categories'
import StaffBranches from './staff-branches'
import { browse, login, manage, photoSource, rows, useResource } from './commerce-api'

const base = '#/gestion'
const status = { pendiente: 'Pendiente', en_atencion: 'En atención', finalizada: 'Finalizada', aprobada: 'Aprobada', rechazada: 'Rechazada' }
const actions = { creado: 'Creación', editado: 'Edición', desactivado: 'Desactivación', precio_publicado: 'Precio publicado' }
const date = new Intl.DateTimeFormat('es-NI', { dateStyle: 'medium', timeStyle: 'short' })
const money = new Intl.NumberFormat('es-NI', { maximumFractionDigits: 2 })
const valueOrDash = value => value ?? '—'
const price = value => value === null || value === undefined ? 'Consultar' : 'C$ ' + money.format(value)

function SignIn({ signedIn }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      signedIn(await login(data.get('username').trim(), data.get('password')))
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }
  return <div className="md md-staff-login">
    <main className="md-card md-form">
      <a className="md-logo" aria-label="Mary Detalles, inicio" href="#/tienda"><span>Mary</span>Detalles</a>
      <h1>Gestión comercial</h1>
      <form onSubmit={submit} className="md-form-grid">
        <label className="md-wide">Usuario<input name="username" autoComplete="username" required /></label>
        <label className="md-wide">Contraseña<input name="password" type="password" autoComplete="current-password" required /></label>
        <div className="md-wide"><Message error={error} /><button className="md-button" disabled={busy}>{busy ? 'Ingresando…' : 'Iniciar sesión'}</button></div>
      </form>
      <p><a href="#/tienda">Volver a la tienda</a></p>
    </main>
  </div>
}

function Message({ error, note }) {
  if (error) return <p className="md-feedback md-error" role="alert">{error}</p>
  if (note) return <p className="md-feedback" role="status">{note}</p>
  return null
}

function Results({ resource, empty, children }) {
  if (resource.loading) return <p className="md-feedback" role="status">Cargando…</p>
  if (resource.error) return <div><Message error={resource.error} />
    <button type="button" className="md-button md-outline" onClick={resource.reload}>Reintentar</button></div>
  return empty ? <p className="md-feedback" role="status">{empty}</p> : children
}

function Table({ headers, children }) {
  return <div className="md-card md-table-wrap"><table className="md-table">
    <thead><tr>{headers.map(header => <th key={header} scope="col">{header}</th>)}</tr></thead>
    <tbody>{children}</tbody>
  </table></div>
}

function Heading({ title, back, action, actionLabel }) {
  return <div className="md-section-heading md-staff-heading">
    <div>{back && <a href={base + back}>← Volver al listado</a>}<h1>{title}</h1></div>
    {action && <a className="md-button" href={base + action}>{actionLabel}</a>}
  </div>
}

function Inventory() {
  const [query, setQuery] = useState('')
  const products = useResource('productos/' + (query ? '?' + new URLSearchParams({ q: query }) : ''), manage)
  const items = rows(products.data)
  return <>
    <Heading title="Productos" action="/productos/nuevo" actionLabel="Nuevo producto" />
    <form className="md-actions md-search" onSubmit={event => {
      event.preventDefault()
      setQuery(new FormData(event.currentTarget).get('q').trim())
    }}>
      <input type="search" name="q" placeholder="Buscar por nombre o descripción" maxLength={180} aria-label="Buscar productos" />
      <button className="md-button md-outline">Buscar</button>
    </form>
    <Results resource={products} empty={!items.length && 'No hay productos para estos filtros.'}>
      <Table headers={['Producto', 'Sucursal', 'Precio publicado', 'Estado', 'Acciones']}>
        {items.map(product => <tr key={product.id}><th scope="row">{product.nombre}</th>
          <td>{product.sucursal?.nombre || '—'}</td><td>{price(product.precio_orientativo)}</td>
          <td><span className="md-badge">{product.activo ? 'Activo' : 'Inactivo'}</span></td>
          <td><a href={base + '/productos/' + product.id} aria-label={'Editar ' + product.nombre}>Editar</a></td>
        </tr>)}
      </Table>
    </Results>
  </>
}

function BranchSelect({ branches, current, required, value, onChange }) {
  return <label>Sucursal<select name="sucursal" required={required} defaultValue={value === undefined ? current ?? '' : undefined}
    value={value} onChange={onChange}>
    <option value="">Selecciona una sucursal</option>
    {current && !branches.some(branch => String(branch.id) === String(current)) && <option value={current}>Sucursal actual no disponible</option>}
    {branches.map(branch => <option key={branch.id} value={branch.id}>{branch.nombre}</option>)}
  </select></label>
}

function ProductForm({ product, branches, categories, admin }) {
  const [saved, setSaved] = useState(product)
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  async function submit(event) {
    event.preventDefault()
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    const changedPhotos = fields.fotos.split('\n').map(text => text.trim()).filter(Boolean)
    const previousPhotos = saved?.fotos ?? []
    const data = {
      nombre: fields.nombre.trim(), descripcion: fields.descripcion.trim(),
      ocasion: fields.ocasion.trim(), personalizacion: fields.personalizacion.trim(),
      destacado: fields.destacado === 'on', activo: fields.activo === 'on',
    }
    if (!saved || fields.categoria !== saved.categoria) data.categoria = fields.categoria
    if (changedPhotos.join('\n') !== previousPhotos.join('\n')) data.fotos = changedPhotos
    const existingPrice = saved?.precio_orientativo ?? null
    const proposedPrice = fields.precio_orientativo || null
    const priceChanged = proposedPrice === null || existingPrice === null
      ? proposedPrice !== existingPrice
      : Number(proposedPrice) !== Number(existingPrice)
    if (!saved || priceChanged) data.precio_orientativo = proposedPrice
    if (admin && (!saved || Number(fields.sucursal) !== saved.sucursal?.id)) data.sucursal = Number(fields.sucursal)

    setBusy(true)
    setNote('')
    setError('')
    try {
      const result = await manage('productos/' + (saved ? saved.id + '/' : ''), { method: saved ? 'PATCH' : 'POST', data })
      if (!saved) {
        window.location.hash = base + '/productos/' + result.id
      } else {
        setSaved(result)
        setNote(priceChanged && !admin ? 'Cambios guardados. El precio propuesto se envió para aprobación.' : 'Producto actualizado.')
      }
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }
  return <><form className="md-card md-form" onSubmit={submit}>
    <div className="md-form-grid">
      <label>Nombre<input name="nombre" required maxLength={180} defaultValue={saved?.nombre} /></label>
      {admin && <BranchSelect branches={branches} current={saved?.sucursal?.id} required />}
      <label>Categoría<select name="categoria" required defaultValue={saved?.categoria || ''}>
        <option value="">Seleccioná una categoría</option>
        {saved && !categories.some(item => item.nombre === saved.categoria)
          && <option value={saved.categoria}>{saved.categoria} · Inactiva</option>}
        {categories.map(item => <option key={item.id} value={item.nombre}>{item.nombre}</option>)}
      </select></label>
      {admin && !categories.length && <p><a href="#/gestion/categorias">Crear una categoría activa</a></p>}
      <label>Ocasión<input name="ocasion" required maxLength={100} defaultValue={saved?.ocasion} /></label>
      <label className="md-wide">Descripción<textarea name="descripcion" required defaultValue={saved?.descripcion} /></label>
      <label className="md-wide">Personalización<textarea name="personalizacion" defaultValue={saved?.personalizacion} /></label>
      <label className="md-wide">Enlaces de fotos, uno por línea<textarea key={saved?.fotos?.join('\n')} name="fotos" defaultValue={saved?.fotos?.join('\n')} /></label>
      <label>{saved && !admin ? 'Proponer precio orientativo (C$)' : 'Precio orientativo (C$)'}
        <input key={String(saved?.precio_orientativo) + note} name="precio_orientativo" type="number" min="0" max="9999999999.99" step="0.01" defaultValue={saved?.precio_orientativo ?? ''} />
      </label>
      {saved && !admin && <p className="md-small">Precio publicado: {price(saved.precio_orientativo)}. Los cambios requieren aprobación.</p>}
      <label className="md-check"><input name="destacado" type="checkbox" defaultChecked={Boolean(saved?.destacado)} /> Destacado</label>
      <label className="md-check"><input name="activo" type="checkbox" defaultChecked={saved?.activo ?? true} /> Activo en la tienda</label>
    </div>
    <Message error={error} note={note} />
    <div className="md-actions"><button className="md-button" disabled={busy}>{busy ? 'Guardando…' : 'Guardar producto'}</button>
      <a className="md-button md-outline" href={base + '/productos'}>Volver</a></div>
  </form>
  {saved ? <ProductPhotos product={saved} onUpload={setSaved} /> : <p className="md-small md-section">Guardá el producto para adjuntar fotos.</p>}</>
}

function ProductPhotos({ product, onUpload }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [note, setNote] = useState('')

  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    const photo = data.get('foto')
    setError('')
    setNote('')
    if (!(photo instanceof File) || !/\.(jpe?g|png|webp)$/i.test(photo.name) || !photo.size || photo.size > 5 * 1024 * 1024) {
      setError('Seleccioná una imagen PNG, JPEG o WebP de hasta 5 MB.')
      return
    }
    setBusy(true)
    try {
      const result = await manage('productos/' + product.id + '/fotos/', { method: 'POST', data })
      onUpload(result)
      form.reset()
      setNote('Foto adjuntada.')
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className="md-card md-form md-section">
    <h2>Fotos del producto</h2>
    {Boolean(product.fotos?.length) && <ul className="md-uploaded-photos">
      {product.fotos.map((url, index) => <li key={index}><img src={photoSource(url)} alt={'Foto ' + (index + 1) + ' de ' + product.nombre} /></li>)}
    </ul>}
    <form onSubmit={submit}>
      <label>Adjuntar una foto<input type="file" name="foto" accept="image/jpeg,image/png,image/webp" required /></label>
      <Message error={error} note={note} />
      <div className="md-actions"><button className="md-button md-outline" disabled={busy}>{busy ? 'Adjuntando.' : 'Adjuntar foto'}</button></div>
    </form>
  </section>
}

function ProductEditor({ id, admin }) {
  const product = useResource(id ? 'productos/' + id + '/' : null, manage)
  const branches = useResource(admin ? 'sucursales/' : null)
  const categories = useResource('categorias/')
  return <>
    <Heading title={id ? 'Editar producto' : 'Nuevo producto'} back="/productos" />
    <Results resource={product}><Results resource={branches}><Results resource={categories}>
      <ProductForm admin={admin} branches={rows(branches.data)} categories={rows(categories.data)} product={product.data} />
    </Results></Results></Results>
  </>
}

function Quotes({ admin }) {
  const [filter, setFilter] = useState('')
  const [branchFilter, setBranchFilter] = useState('')
  const branches = useResource(admin ? 'sucursales/' : null, browse)
  const quotes = useResource('cotizaciones/' + (branchFilter ? '?' + new URLSearchParams({ sucursal: branchFilter }) : ''), manage)
  const items = rows(quotes.data).filter(item => !filter || item.estado === filter)
  return <>
    <Heading title="Solicitudes de cotización" />
    <div className="md-actions md-search">
      <label>Estado<select value={filter} onChange={event => setFilter(event.target.value)}>
        <option value="">Todas las solicitudes</option>
        {['pendiente', 'en_atencion', 'finalizada'].map(option => <option key={option} value={option}>{status[option]}</option>)}
      </select></label>
      {admin && <label>Sucursal<select value={branchFilter} onChange={event => setBranchFilter(event.target.value)}>
        <option value="">Todas las sucursales</option>
        {rows(branches.data).map(branch => <option key={branch.id} value={branch.id}>{branch.nombre}</option>)}
      </select></label>}
    </div>
    <Results resource={quotes} empty={!items.length && 'No hay solicitudes para estos filtros.'}>
      <Table headers={['Solicitud', 'Cliente', 'Producto', 'Sucursal', 'Estado', 'Recibida']}>
        {items.map(item => <tr key={item.id}>
          <th scope="row"><a href={base + '/cotizaciones/' + item.id}>#{item.id}</a></th>
          <td>{item.nombre}</td><td>{item.producto_nombre}</td><td>{item.sucursal_nombre}</td>
          <td><span className="md-badge">{status[item.estado]}</span></td><td>{date.format(new Date(item.creada_en))}</td>
        </tr>)}
      </Table>
    </Results>
  </>
}

function QuoteState({ record }) {
  const [current, setCurrent] = useState(record.estado)
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setNote('')
    setError('')
    try {
      const saved = await manage('cotizaciones/' + record.id + '/', { method: 'PATCH', data: { estado: current } })
      setCurrent(saved.estado)
      setNote('Estado actualizado.')
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }
  return <form className="md-card md-form" onSubmit={submit}>
    <h2>Estado de atención</h2>
    <label>Estado<select value={current} onChange={event => setCurrent(event.target.value)}>
      {['pendiente', 'en_atencion', 'finalizada'].map(item => <option key={item} value={item}>{status[item]}</option>)}
    </select></label>
    <Message error={error} note={note} />
    <button className="md-button" disabled={busy}>{busy ? 'Guardando…' : 'Actualizar estado'}</button>
  </form>
}

function Observations({ id }) {
  const endpoint = 'cotizaciones/' + id + '/observaciones/'
  const resource = useResource(endpoint, manage)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const items = rows(resource.data)

  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const nota = new FormData(form).get('nota').trim()
    setError('')
    setBusy(true)
    try {
      await manage(endpoint, { method: 'POST', data: { nota } })
      form.reset()
      resource.reload()
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className="md-card md-form">
    <h2>Observaciones internas</h2>
    <Results resource={resource} empty={!items.length && 'Todavía no hay observaciones.'}>
      <ul className="md-observations">{items.map(item => <li key={item.id}>
        <strong>{item.usuario_nombre || 'Usuario'}</strong><time dateTime={item.fecha}>{date.format(new Date(item.fecha))}</time>
        <p>{item.nota}</p>
      </li>)}</ul>
    </Results>
    <form onSubmit={submit}><label>Nueva observación<textarea name="nota" required maxLength={2000} /></label>
      <Message error={error} /><button className="md-button" disabled={busy}>{busy ? 'Guardando…' : 'Añadir observación'}</button>
    </form>
  </section>
}

function QuoteDetail({ id }) {
  const resource = useResource('cotizaciones/' + id + '/', manage)
  const record = resource.data
  return <>
    <Heading title={'Cotización #' + id} back="/cotizaciones" />
    <Results resource={resource}>{record && <>
      <div className="md-staff-grid">
        <section className="md-card md-form"><h2>Datos de la solicitud</h2>
          <dl className="md-quote-data">
            <div><dt>Cliente</dt><dd>{record.nombre}</dd></div>
            <div><dt>Teléfono</dt><dd><a href={'tel:' + record.telefono.replace(/[^\d+]/g, '')}>{record.telefono}</a></dd></div>
            <div><dt>Producto</dt><dd>{record.producto_nombre}</dd></div>
            <div><dt>Sucursal</dt><dd>{record.sucursal_nombre}</dd></div>
            <div><dt>Recibida</dt><dd>{date.format(new Date(record.creada_en))}</dd></div>
            <div><dt>Detalles</dt><dd>{record.detalles || 'Sin detalles adicionales.'}</dd></div>
          </dl>
        </section>
        <QuoteState record={record} />
      </div>
      <div className="md-section"><Observations id={id} /></div>
    </>}</Results>
  </>
}

function Accounts() {
  const accounts = useResource('cuentas/', manage)
  const branches = useResource('sucursales/')
  const items = rows(accounts.data)
  return <>
    <Heading title="Cuentas del personal" action="/cuentas/nueva" actionLabel="Nueva cuenta" />
    <Results resource={accounts} empty={!items.length && 'No hay cuentas de personal.'}>
      <Table headers={['Usuario', 'Nombre', 'Rol', 'Sucursal', 'Estado', 'Acciones']}>
        {items.map(item => <tr key={item.id}>
          <th scope="row">{item.username}</th><td>{[item.first_name, item.last_name].filter(Boolean).join(' ') || '—'}</td>
          <td>{item.rol === 'administrador' ? 'Administrador' : 'Vendedor'}</td>
          <td>{rows(branches.data).find(branch => branch.id === item.sucursal)?.nombre || valueOrDash(item.sucursal)}</td>
          <td>{item.is_active ? 'Activa' : 'Inactiva'}</td>
          <td><a href={base + '/cuentas/' + item.id} aria-label={'Editar cuenta de ' + item.username}>Editar</a></td>
        </tr>)}
      </Table>
    </Results>
  </>
}

function AccountForm({ account, branches, user }) {
  const [role, setRole] = useState(account?.rol ?? 'vendedor')
  const [selectedBranch, setSelectedBranch] = useState(String(account?.sucursal ?? ''))
  const [active, setActive] = useState(account?.is_active ?? true)
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  const editingSelf = account?.username === user.username

  async function submit(event) {
    event.preventDefault()
    const data = Object.fromEntries(new FormData(event.currentTarget))
    data.rol = role
    data.is_active = active
    data.sucursal = role === 'vendedor' && selectedBranch ? Number(selectedBranch) : null
    if (!data.password) delete data.password
    setBusy(true)
    setNote('')
    setError('')
    try {
      const result = await manage('cuentas/' + (account ? account.id + '/' : ''), { method: account ? 'PATCH' : 'POST', data })
      if (!account) window.location.hash = base + '/cuentas/' + result.id
      else setNote('Cuenta actualizada.')
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <form className="md-card md-form" onSubmit={submit}>
    <div className="md-form-grid">
      <label>Usuario<input name="username" autoComplete="off" required maxLength={150} defaultValue={account?.username} /></label>
      <label>Correo electrónico<input name="email" type="email" maxLength={254} defaultValue={account?.email} /></label>
      <label>Nombre<input name="first_name" maxLength={150} defaultValue={account?.first_name} /></label>
      <label>Apellido<input name="last_name" maxLength={150} defaultValue={account?.last_name} /></label>
      <label>Rol<select value={role} disabled={editingSelf} onChange={event => setRole(event.target.value)}>
        <option value="vendedor">Vendedor</option><option value="administrador">Administrador</option>
      </select></label>
      {role === 'vendedor' && <BranchSelect branches={branches} current={account?.sucursal} required={active}
        value={selectedBranch} onChange={event => setSelectedBranch(event.target.value)} />}
      <label>{account ? 'Cambiar contraseña (opcional)' : 'Contraseña'}
        <input name="password" type="password" autoComplete="new-password" required={!account} maxLength={128} />
      </label>
      <label className="md-check"><input type="checkbox" checked={active} disabled={editingSelf} onChange={event => setActive(event.target.checked)} /> Cuenta activa</label>
    </div>
    <Message error={error} note={note} />
    <div className="md-actions"><button className="md-button" disabled={busy}>{busy ? 'Guardando…' : 'Guardar cuenta'}</button>
      <a className="md-button md-outline" href={base + '/cuentas'}>Volver</a></div>
  </form>
}

function AccountEditor({ id, user }) {
  const account = useResource(id ? 'cuentas/' + id + '/' : null, manage)
  const branches = useResource('sucursales/')
  return <>
    <Heading title={id ? 'Editar cuenta' : 'Nueva cuenta'} back="/cuentas" />
    <Results resource={account}><Results resource={branches}>
      <AccountForm account={account.data} branches={rows(branches.data)} user={user} />
    </Results></Results>
  </>
}

function Prices() {
  const [filter, setFilter] = useState('pendiente')
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  const prices = useResource('precios/' + (filter ? '?' + new URLSearchParams({ estado: filter }) : ''), manage)
  const items = rows(prices.data)

  async function resolve(id, decision) {
    setBusy(true)
    setNote('')
    setError('')
    try {
      const row = await manage('precios/' + id + '/resolver/', { method: 'POST', data: { decision } })
      setNote('Solicitud #' + row.id + ' · ' + status[row.estado])
      prices.reload()
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <>
    <Heading title="Aprobación de precios" />
    <label className="md-search">Estado<select value={filter} onChange={event => setFilter(event.target.value)}>
      <option value="">Todas las solicitudes</option>
      {['pendiente', 'aprobada', 'rechazada'].map(option => <option key={option} value={option}>{status[option]}</option>)}
    </select></label>
    <Message error={error} note={note} />
    <Results resource={prices} empty={!items.length && 'No hay solicitudes para este estado.'}>
      <Table headers={['Producto', 'Precio anterior', 'Precio propuesto', 'Solicitante', 'Estado', 'Acciones']}>
        {items.map(item => <tr key={item.id}>
          <th scope="row"><a href={base + '/productos/' + item.producto}>{item.producto_nombre}</a></th>
          <td>{price(item.precio_anterior)}</td><td>{price(item.precio_propuesto)}</td>
          <td>{valueOrDash(item.solicitado_por)}</td><td>{status[item.estado]}</td>
          <td>{item.estado === 'pendiente' ? <div className="md-actions">
            <button type="button" className="md-button" disabled={busy} onClick={() => resolve(item.id, 'aprobar')}>Aprobar</button>
            <button type="button" className="md-button md-outline" disabled={busy} onClick={() => resolve(item.id, 'rechazar')}>Rechazar</button>
          </div> : valueOrDash(item.resuelto_por)}</td>
        </tr>)}
      </Table>
    </Results>
  </>
}

function History() {
  const history = useResource('historial/', manage)
  const items = rows(history.data)
  return <>
    <Heading title="Historial del catálogo" />
    <Results resource={history} empty={!items.length && 'Aún no hay cambios registrados.'}>
      <Table headers={['Fecha', 'Producto', 'Usuario', 'Acción', 'Detalle']}>
        {items.map(item => <tr key={item.id}>
          <th scope="row">{date.format(new Date(item.creado_en))}</th><td>{item.producto_nombre}</td>
          <td>{valueOrDash(item.usuario)}</td><td>{actions[item.accion] || item.accion}</td>
          <td>{item.accion === 'precio_publicado'
            ? price(item.detalles?.precio_anterior) + ' → ' + price(item.detalles?.precio_nuevo)
            : item.detalles?.campos?.join(', ') || '—'}</td>
        </tr>)}
      </Table>
    </Results>
  </>
}

const sections = [
  ['productos', 'Productos'], ['cotizaciones', 'Cotizaciones'], ['categorias', 'Categorías'],
  ['sucursales', 'Sucursales'],
  ['cuentas', 'Cuentas'], ['precios', 'Precios'], ['historial', 'Historial'],
]

function StaffContent({ path, admin, user }) {
  const [, , section = 'productos', id] = path.split('/')
  const validId = /^\d+$/.test(id ?? '')
  if (section === 'productos' && (validId || id === 'nuevo')) return <ProductEditor id={validId ? id : null} admin={admin} />
  if (section === 'productos' && !id) return <Inventory />
  if (section === 'cotizaciones' && validId) return <QuoteDetail id={id} />
  if (section === 'cotizaciones' && !id) return <Quotes admin={admin} />
  if (admin && section === 'categorias' && (!id || validId)) return <StaffCategories key={id} id={id} />
  if (admin && section === 'sucursales' && (!id || validId)) return <StaffBranches id={id} />
  if (admin && section === 'cuentas' && (validId || id === 'nueva')) return <AccountEditor id={validId ? id : null} user={user} />
  if (admin && section === 'cuentas' && !id) return <Accounts />
  if (admin && section === 'precios' && !id) return <Prices />
  if (admin && section === 'historial' && !id) return <History />
  return <><h1>Página no disponible</h1><a href={base}>Volver a gestión comercial</a></>
}

export default function Staff({ path }) {
  const [user, setUser] = useState(getStaffSession)
  useEffect(() => {
    const onExpired = () => setUser(null)
    window.addEventListener('commerce-session-ended', onExpired)
    return () => window.removeEventListener('commerce-session-ended', onExpired)
  }, [])

  function updateUser(value) {
    staffSession(value)
    setUser(value)
  }

  if (!user) return <SignIn signedIn={updateUser} />
  const admin = user.usuario.rol === 'administrador'
  return <div className="md">
    <header className="md-staff-header"><div className="md-container">
      <div className="md-staff-top"><a className="md-logo" href={base} aria-label="Mary Detalles, gestión comercial"><span>Mary</span>Detalles</a>
        <strong>Gestión comercial</strong><div className="md-actions">
          <span>{user.usuario.username} · {admin ? 'Administrador' : 'Vendedor'}</span>
          <button type="button" className="md-button md-outline" onClick={() => updateUser(null)}>Cerrar sesión</button>
        </div>
      </div>
      <nav className="md-nav" aria-label="Gestión comercial">
        {(admin ? sections : sections.slice(0, 2)).map(([section, label]) => <a key={section}
          href={base + '/' + section} aria-current={path.startsWith('/gestion/' + section) || (path === '/gestion' && section === 'productos') ? 'page' : undefined}>{label}</a>)}
        <a href="#/leads">CRM</a><a href="#/tienda">Tienda</a>
      </nav>
    </div></header>
    <main className="md-container md-main md-staff-main"><StaffContent path={path} admin={admin} user={user.usuario} /></main>
  </div>
}
