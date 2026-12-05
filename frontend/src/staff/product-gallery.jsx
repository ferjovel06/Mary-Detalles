import { useEffect, useId, useRef, useState } from 'react'
import { photoSource } from '../shared/commerce-api'

const accepted = 'image/jpeg,image/png,image/webp'
const validFile = file => /\.(jpe?g|png|webp)$/i.test(file.name) && file.size > 0 && file.size <= 5 * 1024 * 1024

function FilePreview({ file }) {
  const image = useRef(null)
  useEffect(() => {
    const source = URL.createObjectURL(file)
    image.current.src = source
    return () => URL.revokeObjectURL(source)
  }, [file])
  return <img ref={image} alt={'Vista previa de ' + file.name} />
}

export default function ProductGallery({ photos, files, onPhotos, onFiles, busy }) {
  const inputId = useId()
  const nextId = useRef(0)
  const [error, setError] = useState('')
  const [url, setUrl] = useState('')

  function selectFiles(selected) {
    const batch = Array.from(selected)
    const valid = batch.filter(validFile)
    setError(valid.length === batch.length ? '' : 'Cada imagen debe ser JPG, PNG o WebP y pesar hasta 5 MB.')
    onFiles([...files, ...valid.map(file => ({ id: nextId.current++, file }))])
  }

  function addLink() {
    const value = url.trim()
    if (!URL.canParse(value) || !['https:', 'http:'].includes(new URL(value).protocol)) {
      setError('Ingresá un enlace de imagen que comience con https:// o http://.')
      return
    }
    if (photos.includes(value)) {
      setError('Esta imagen ya está en la galería.')
      return
    }
    onPhotos([...photos, value])
    setUrl('')
    setError('')
  }

  return <fieldset className="md-product-gallery md-wide" disabled={busy}>
    <legend>Fotos del producto</legend>
    <div className="md-photo-drop" onDragOver={event => event.preventDefault()} onDrop={event => {
      event.preventDefault()
      if (!busy) selectFiles(event.dataTransfer.files)
    }}>
      <label htmlFor={inputId}>Elegir imágenes o arrastrarlas aquí</label>
      <input id={inputId} type="file" accept={accepted} multiple onChange={event => {
        selectFiles(event.target.files)
        event.target.value = ''
      }} />
      <small>JPG, PNG o WebP · Hasta 5 MB por foto</small>
    </div>
    {(photos.length > 0 || files.length > 0) && <ul className="md-uploaded-photos">
      {photos.map((photo, index) => <li key={index + ':' + photo}>
        <img src={photoSource(photo)} alt={'Foto ' + (index + 1) + ' del producto'} />
        {index === 0 ? <small>Principal</small> : <button type="button" className="md-button md-outline"
          onClick={() => onPhotos([photo, ...photos.filter((_, position) => position !== index)])}>Hacer principal</button>}
        <button type="button" className="md-button md-outline" aria-label={'Quitar foto ' + (index + 1)}
          onClick={() => onPhotos(photos.filter((_, position) => position !== index))}>Quitar</button>
      </li>)}
      {files.map(({ id, file }) => <li key={id}>
        <FilePreview file={file} />
        <small>{file.name}</small>
        <button type="button" className="md-button md-outline" aria-label={'Quitar ' + file.name}
          onClick={() => onFiles(files.filter(item => item.id !== id))}>Quitar</button>
      </li>)}
    </ul>}
    <details>
      <summary>Agregar una imagen por enlace</summary>
      <label>URL de la imagen<input type="text" inputMode="url" value={url} onChange={event => setUrl(event.target.value)}
        onKeyDown={event => {
          if (event.key === 'Enter') {
            event.preventDefault()
            addLink()
          }
        }} /></label>
      <button type="button" className="md-button md-outline" onClick={addLink}>Agregar enlace</button>
    </details>
    {error && <p className="md-feedback md-error" role="alert">{error}</p>}
  </fieldset>
}
