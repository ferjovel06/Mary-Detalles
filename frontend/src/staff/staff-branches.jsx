import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { manage, photoSource, rows, useResource } from '../shared/commerce-api'
import { mapLink, mapPosition } from '../shared/branch-map'

const path = 'sucursales/'
const href = '#/gestion/sucursales'
const BranchMapPicker = lazy(() => import('./branch-map-picker'))

const weekdays = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']

function BranchHours({ schedule, legacy, disabled, onToggleDay, onChangeTime, onClearLegacy }) {
  return <fieldset className="md-location-field md-branch-hours" disabled={disabled}>
    <legend>Horario semanal</legend>
    <p>Marcá los días de atención e indicá la hora de apertura y cierre.</p>
    {legacy && <div className="md-branch-hours-legacy">
      <p>Horario anterior: {legacy}. Revisá los días antes de reemplazarlo.</p>
      <button type="button" className="md-button md-outline" onClick={onClearLegacy}>Quitar horario anterior</button>
    </div>}
    {weekdays.map((day, index) => {
      const hours = schedule[index]
      return <div key={day} className="md-branch-hours-day">
        <label className="md-check"><input type="checkbox" checked={Boolean(hours)}
          onChange={event => onToggleDay(index, event.target.checked)} /> {day}</label>
        {hours && <div className="md-branch-hours-times">
          <label>Apertura<input type="time" aria-label={'Apertura ' + day} value={hours.apertura} required
            onChange={event => onChangeTime(index, 'apertura', event.target.value)} /></label>
          <label>Cierre<input type="time" aria-label={'Cierre ' + day} value={hours.cierre} required
            onChange={event => onChangeTime(index, 'cierre', event.target.value)} /></label>
        </div>}
      </div>
    })}
  </fieldset>
}

function BranchForm({ branch, onSaved }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState('')
  const [mapUrl, setMapUrl] = useState(branch?.mapa_url ?? '')
  const [photoUrl, setPhotoUrl] = useState(branch?.foto_url ?? '')
  const [preview, setPreview] = useState('')
  const [schedule, setSchedule] = useState(() => Object.fromEntries((branch?.horarios ?? []).map(day => [day.dia, day])))
  const [scheduleChanged, setScheduleChanged] = useState(false)
  const [legacyHours, setLegacyHours] = useState(branch?.horarios?.length ? '' : branch?.horario ?? '')
  const position = useMemo(() => mapPosition(mapUrl), [mapUrl])

  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview)
  }, [preview])

  function toggleDay(day, enabled) {
    setSchedule(current => ({
      ...current,
      [day]: enabled ? { dia: day, apertura: '', cierre: '' } : null,
    }))
    setScheduleChanged(true)
  }

  function changeTime(day, field, value) {
    setSchedule(current => ({ ...current, [day]: { ...current[day], [field]: value } }))
    setScheduleChanged(true)
  }

  function clearLegacy() {
    setLegacyHours('')
    setScheduleChanged(true)
  }

  async function save(event) {
    event.preventDefault()
    const form = event.currentTarget
    const fields = new FormData(form)
    const hasPhoto = Boolean(fields.get('foto')?.name)
    const active = fields.has('activa')
    if (!hasPhoto) fields.delete('foto')
    fields.set('foto_url', photoUrl)
    fields.set('activa', String(active))
    const data = hasPhoto ? fields : { ...Object.fromEntries(fields), activa: active }
    if (scheduleChanged) {
      const hours = Object.values(schedule).filter(Boolean)
      if (hasPhoto) fields.set('horarios', JSON.stringify(hours))
      else data.horarios = hours
    }
    setBusy(true)
    setError('')
    setSaved('')
    try {
      const result = await manage(branch ? path + branch.id + '/' : path, {
        method: branch ? 'PATCH' : 'POST',
        data,
      })
      if (!branch) {
        form.reset()
        setMapUrl('')
      }
      form.elements.foto.value = ''
      setPreview('')
      setPhotoUrl(branch ? result.foto_url : '')
      setSchedule(Object.fromEntries((branch ? result.horarios ?? [] : []).map(day => [day.dia, day])))
      setLegacyHours(branch && !result.horarios?.length ? result.horario : '')
      setScheduleChanged(false)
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
    <label>Dirección<input name="direccion" maxLength={255} defaultValue={branch?.direccion} /></label>
    <BranchHours schedule={schedule} legacy={legacyHours} disabled={busy}
      onToggleDay={toggleDay} onChangeTime={changeTime} onClearLegacy={clearLegacy} />
    <label>Teléfono<input name="telefono" type="tel" maxLength={25} defaultValue={branch?.telefono} /></label>
    <fieldset className="md-location-field" disabled={busy}>
      <legend>Foto de la sucursal</legend>
      {(preview || photoUrl) && <img src={preview || photoSource(photoUrl)} width="200" alt="Vista previa de la sucursal" />}
      <label>Seleccionar foto<input name="foto" type="file" accept="image/jpeg,image/png,image/webp"
        onChange={event => {
          const file = event.target.files[0]
          setPreview(file ? URL.createObjectURL(file) : '')
        }} /></label>
      <small>JPG, PNG o WebP · Hasta 5 MB</small>
      {photoUrl && <button type="button" className="md-button md-outline" onClick={() => setPhotoUrl('')}>Quitar foto guardada</button>}
    </fieldset>
    <fieldset className="md-location-field">
      <legend>Ubicación (opcional)</legend>
      <p>Acercá el mapa y tocá el punto exacto de la sucursal.</p>
      <Suspense fallback={<p role="status">Cargando mapa…</p>}>
        <BranchMapPicker position={position} disabled={busy} onSelect={point => setMapUrl(mapLink(point))} />
      </Suspense>
      <label>Enlace al mapa<input name="mapa_url" type="url" maxLength={500} value={mapUrl}
        readOnly={busy} onChange={event => setMapUrl(event.target.value)} placeholder="También podés pegar un enlace de ubicación" /></label>
    </fieldset>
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
      {resource.data && <BranchForm key={resource.data.id} branch={resource.data} />}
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
