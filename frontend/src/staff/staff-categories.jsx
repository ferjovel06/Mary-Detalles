import { useState } from 'react'
import { manage, rows, useResource } from '../shared/commerce-api'

const path = 'categorias/'
const href = '#/gestion/categorias'

function CategoryEditor({ category, reload }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function save(event) {
    event.preventDefault()
    const form = event.currentTarget
    const fields = new FormData(form)
    setBusy(true)
    setError('')
    try {
      await manage(category ? path + category.id + '/' : path, {
        method: category ? 'PATCH' : 'POST',
        data: {
          nombre: fields.get('nombre'),
          descripcion: fields.get('descripcion'),
          activa: fields.has('activa'),
        },
      })
      if (category) window.location.hash = href
      else form.reset()
      reload()
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!window.confirm('¿Eliminar esta categoría?')) return
    setBusy(true)
    setError('')
    try {
      await manage(path + category.id + '/', { method: 'DELETE' })
      window.location.hash = href
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return <form className="md-card md-form" onSubmit={save}>
    <h2>{category ? 'Editar categoría' : 'Nueva categoría'}</h2>
    <label>Nombre<input name="nombre" required maxLength={100} defaultValue={category?.nombre} /></label>
    <label>Descripción<textarea name="descripcion" maxLength={500} defaultValue={category?.descripcion} /></label>
    <label className="md-check"><input name="activa" type="checkbox" defaultChecked={category?.activa ?? true} /> Activa</label>
    {error && <p role="alert">{error}</p>}
    <div className="md-actions">
      <button className="md-button" disabled={busy}>Guardar categoría</button>
      {category && <>
        <a className="md-button md-outline" href={href}>Volver</a>
        <button className="md-button md-outline" type="button" disabled={busy} onClick={remove}>Eliminar</button>
      </>}
    </div>
  </form>
}

export default function StaffCategories({ id }) {
  const resource = useResource(id ? path + id + '/' : path, manage)
  const categories = rows(resource.data)
  if (resource.loading) return <p role="status">Cargando categorías…</p>
  if (resource.error) return <><p role="alert">{resource.error}</p><a href={href}>Volver a categorías</a></>
  if (id) return <CategoryEditor category={resource.data} reload={resource.reload} />
  return <section>
    <h1>Categorías</h1>
    <div className="md-form-grid">
      <div className="md-card md-form">
        {categories.length ? <ul>{categories.map(item => <li key={item.id}>
          <a href={href + '/' + item.id}>{item.nombre}</a>{!item.activa && ' · Inactiva'}
        </li>)}</ul> : <p>Todavía no hay categorías.</p>}
      </div>
      <CategoryEditor reload={resource.reload} />
    </div>
  </section>
}
