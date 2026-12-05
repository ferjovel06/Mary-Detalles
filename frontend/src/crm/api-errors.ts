export type FormFeedback = {
  fields: Record<string, string>
  message: string
}

export const emptyFeedback: FormFeedback = { fields: {}, message: '' }

export class ApiValidationError extends Error {
  constructor(
    message: string,
    readonly errors: Record<string, string>,
  ) {
    super(message)
  }
}

export function validationMessages(payload: unknown): Record<string, string> {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return {}
  return Object.fromEntries(Object.entries(payload).flatMap(([key, value]) => {
    const messages = (Array.isArray(value) ? value : [value])
      .filter((item): item is string => typeof item === 'string' && item.trim() !== '')
    return messages.length ? [[key, messages.join(' ')]] : []
  }))
}

export function formFeedback(error: unknown, fields: readonly string[]): FormFeedback {
  const message = error instanceof Error ? error.message : 'Ocurri\u00f3 un error.'
  if (!(error instanceof ApiValidationError)) return { fields: {}, message }

  const entries = Object.entries(error.errors)
  const fieldErrors = Object.fromEntries(entries.filter(([field]) => fields.includes(field)))
  const general = entries.filter(([field]) => !fields.includes(field)).map(([, text]) => text)
  return {
    fields: fieldErrors,
    message: general.join(' ') || (entries.length ? '' : message),
  }
}
