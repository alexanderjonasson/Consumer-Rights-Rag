// Mirrors the response models in src/consumer_rights_rag/main.py
export type DocumentOut = { id: number; filename: string; chunk_count: number }

export type Citation = {
  document: string
  chunk_id: number
  page: number | null
  text: string
  score: number
}

export type AskOut = { answer: string; citations: Citation[] }

const readJson = async <T>(response: Response): Promise<T> => {
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail ?? `Request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}

export const listDocuments = async (): Promise<DocumentOut[]> =>
  readJson(await fetch('/api/documents'))

export const uploadDocument = async (file: File): Promise<DocumentOut> => {
  const form = new FormData()
  form.append('file', file)
  return readJson(await fetch('/api/documents', { method: 'POST', body: form }))
}

export const ask = async (question: string): Promise<AskOut> =>
  readJson(
    await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    }),
  )
