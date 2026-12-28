import demo from './demo.json'

// Mirrors the response models in src/consumer_rights_rag/main.py
export type DocumentOut = { id: number; filename: string; chunk_count: number }

export type Citation = {
  document: string
  chunk_id: number
  page: number | null
  section?: string | null // missing in recordings made before sections were stored
  text: string
  score: number
}

export type AskOut = {
  // unsourced: the model answered without a source, so the backend withholds the answer
  status: 'answered' | 'not_found' | 'unsourced'
  answer: string
  citations: Citation[]
}

// `vite build --mode demo` makes the public demo: recorded answers, no backend, no cost
export const IS_DEMO = import.meta.env.MODE === 'demo'
// Behind IS_DEMO, so the normal build leaves the recording out
export const RECORDED_ANSWERS = (IS_DEMO ? demo.answers : []) as (AskOut & { question: string })[]
export const RECORDED_DATE = IS_DEMO ? demo.recorded : ''

// What the user reads for each error status (the backend's detail text is for developers)
const STATUS_MESSAGES: Record<number, string> = {
  413: 'Filen är för stor.',
  415: 'Bara PDF- och textfiler kan laddas upp.',
  422: 'Det gick inte att läsa någon text ur filen.',
  502: 'Det gick inte att ta fram ett svar just nu. Försök igen om en stund.',
  503: 'Frågetjänsten är inte igång just nu.',
  504: 'Svaret tog för lång tid. Försök igen.',
}

const readJson = async <T>(response: Response): Promise<T> => {
  if (!response.ok) {
    throw new Error(
      STATUS_MESSAGES[response.status] ?? `Något gick fel (fel ${response.status}). Försök igen.`,
    )
  }
  return response.json() as Promise<T>
}

export const listDocuments = async (): Promise<DocumentOut[]> =>
  IS_DEMO ? demo.documents : readJson(await fetch('/api/documents'))

export const uploadDocument = async (file: File): Promise<DocumentOut> => {
  const form = new FormData()
  form.append('file', file)
  return readJson(await fetch('/api/documents', { method: 'POST', body: form }))
}

export const ask = async (question: string): Promise<AskOut> => {
  if (IS_DEMO) {
    const recorded = RECORDED_ANSWERS.find((answer) => answer.question === question)
    if (!recorded) throw new Error('Frågan är inte inspelad.')
    return recorded
  }
  return readJson(
    await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    }),
  )
}
