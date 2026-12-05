import { cloneElement, useId } from 'react'
import type { AriaAttributes, ReactElement } from 'react'

export default function FormField({ label, error, wide, children }: {
  label: string
  error?: string
  wide?: boolean
  children: ReactElement<AriaAttributes>
}) {
  const errorId = useId()
  return <label className={wide ? 'wide' : undefined}>
    {label}
    {error ? cloneElement(children, {
      'aria-invalid': true,
      'aria-describedby': [children.props['aria-describedby'], errorId].filter(Boolean).join(' '),
    }) : children}
    {error && <span id={errorId} className="crm-field-error" role="alert">{error}</span>}
  </label>
}
