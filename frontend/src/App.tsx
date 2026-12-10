import { useEffect, useState, type FormEvent } from 'react'
import { ask, listDocuments, uploadDocument, type AskOut, type DocumentOut } from './api'

const errorMessage = (error: unknown) => (error instanceof Error ? error.message : String(error))

const App = () => {
  const [documents, setDocuments] = useState<DocumentOut[]>([])
  const [uploading, setUploading] = useState(false)
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState<AskOut | null>(null)
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    listDocuments()
      .then(setDocuments)
      .catch((e: unknown) => setError(errorMessage(e)))
  }, [])

  const handleUpload = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const file = new FormData(form).get('file')
    if (!(file instanceof File) || file.size === 0) return
    setUploading(true)
    setError(null)
    try {
      const uploaded = await uploadDocument(file)
      setDocuments((current) => [...current, uploaded])
      form.reset()
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setUploading(false)
    }
  }

  const handleAsk = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!question.trim()) return
    setAsking(true)
    setError(null)
    setResult(null)
    try {
      setResult(await ask(question))
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setAsking(false)
    }
  }

  return (
    <main>
      <h1>Fråga konsumentlagarna</h1>
      <p className="lead">
        Svaren bygger bara på de uppladdade lagtexterna och visar vilka stycken de kommer ifrån.
        Det här är inte juridisk rådgivning.
      </p>

      <section aria-labelledby="ask-heading">
        <h2 id="ask-heading">Ställ en fråga</h2>
        <form onSubmit={handleAsk} className="ask-form">
          <label htmlFor="question">Din fråga</label>
          <textarea
            id="question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            maxLength={2000}
            rows={3}
            placeholder="Till exempel: Hur länge har jag ångerrätt när jag handlar på nätet?"
          />
          <button type="submit" disabled={asking || !question.trim()}>
            {asking ? 'Söker svar…' : 'Fråga'}
          </button>
        </form>

        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}

        <div aria-live="polite">
          {result && (
            <article className="answer">
              <h3>Svar</h3>
              <p>{result.answer}</p>
              {result.citations.length > 0 && (
                <>
                  <h3>Källor</h3>
                  <ol className="citations">
                    {result.citations.map((c) => (
                      <li key={c.chunk_id}>
                        <details>
                          <summary>
                            {c.document}
                            {c.page !== null && `, sida ${c.page}`}
                            <span className="score"> (likhet {c.score.toFixed(2)})</span>
                          </summary>
                          <blockquote>{c.text}</blockquote>
                        </details>
                      </li>
                    ))}
                  </ol>
                </>
              )}
            </article>
          )}
        </div>
      </section>

      <section aria-labelledby="docs-heading">
        <h2 id="docs-heading">Dokument</h2>
        {documents.length === 0 ? (
          <p>Inga dokument uppladdade än.</p>
        ) : (
          <ul className="documents">
            {documents.map((d) => (
              <li key={d.id}>
                {d.filename} <span className="muted">({d.chunk_count} stycken)</span>
              </li>
            ))}
          </ul>
        )}
        <form onSubmit={handleUpload} className="upload-form">
          <label htmlFor="file">Ladda upp PDF eller textfil</label>
          <input id="file" name="file" type="file" accept=".pdf,.txt" />
          <button type="submit" disabled={uploading}>
            {uploading ? 'Laddar upp…' : 'Ladda upp'}
          </button>
        </form>
      </section>
    </main>
  )
}

export default App
