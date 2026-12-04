import { useState } from 'react'
import { manage, rows, useResource } from './commerce-api'

const path = 'sucursales/'
const href = '#/gestion/sucursales'

function BranchForm({ branch, onSaved }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState('')

  async function save(event) {
    event.preventDefault()
    const form = event.currentTarget
    const fields = new FormData(form)
    const data = { ...Object.fromEntries(fields), activa: fields.has('activa') }
    setBusy(true)
    setError('')
    setSaved('')
    try {
      await manage(branch ? path + branch.id + '/' : path, {
        method: branch ? 'PATCH' : 'POST',
        data,
      })
      if (!branch) form.reset()
      setSaved(branch ? 'Cambios guardados.' : 'Sucursal registrada.')
      onSaved?.()
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <form className="md-card md-form" onSubmit={save}>
    <h2>{branch ? 'Editar sucursal' : 'Nueva sucursal'}</h2>
    <label>Nombre<input name="nombre" required maxLength={120} defaultValue={branch?.nombre} /></label>
    <label>Dirección<input name="direccion" required maxLength={255} defaultValue={branch?.direccion} /></label>
    <label>Horario<input name="horario" required maxLength={200} defaultValue={branch?.horario} /></label>
    <label>Teléfono<input name="telefono" type="tel" required maxLength={25} defaultValue={branch?.telefono} /></label>
    <label>Enlace al mapa (opcional)<input name="mapa_url" type="url" maxLength={500} defaultValue={branch?.mapa_url} /></label>
    <label className="md-check"><input name="activa" type="checkbox" defaultChecked={branch?.activa ?? true} /> Activa</label>
    {branch && <p>Al desactivar una sucursal, esta y sus productos se ocultan de la tienda y sus vendedores pierden el acceso a la gestión comercial.</p>}
    {error && <p className="md-feedback md-error" role="alert">{error}</p>}
    {saved && <p className="md-feedback" role="status">{saved}</p>}
    <div className="md-actions">
      <button className="md-button" disabled={busy}>{branch ? 'Guardar cambios' : 'Registrar sucursal'}</button>
      {branch && <a className="md-button md-outline" href={href}>Volver a sucursales</a>}
    </div>
  </form>
}

export default function StaffBranches({ id }) {
  const resource = useResource(id ? path + id + '/' : path, manage)
  const branches = rows(resource.data)

  return <section>
    <h1>Sucursales</h1>
    {id ? <>
      {resource.loading && <p role="status">Cargando sucursal.</p>}
      {resource.error && <><p role="alert">{resource.error}</p><a href={href}>Volver a sucursales</a></>}
      {resource.data && <BranchForm branch={resource.data} />}
    </> : <div className="md-form-grid">
      <div className="md-card md-form">
        <h2>Sucursales registradas</h2>
        {resource.loading && <p role="status">Cargando sucursales.</p>}
        {resource.error && <p role="alert">{resource.error}</p>}
        {resource.data && (branches.length ? <ul>{branches.map(branch => <li key={branch.id}>
          <a href={href + '/' + branch.id}>{branch.nombre}</a> · {branch.activa ? 'Activa' : 'Inactiva'}
        </li>)}</ul> : <p>Todavía no hay sucursales registradas.</p>)}
      </div>
      <BranchForm onSaved={resource.reload} />
    </div>}
  </section>
}
