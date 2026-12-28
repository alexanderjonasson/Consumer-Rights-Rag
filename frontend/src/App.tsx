import { useEffect, useRef, useState, type CSSProperties, type FormEvent, type KeyboardEvent } from 'react'
import {
  ask,
  IS_DEMO,
  listDocuments,
  RECORDED_ANSWERS,
  RECORDED_DATE,
  uploadDocument,
  type AskOut,
  type DocumentOut,
} from './api'

const EXAMPLES = IS_DEMO
  ? RECORDED_ANSWERS.map((answer) => answer.question)
  : [
      'Vem betalar returfrakten om jag ångrar ett köp på nätet?',
      'Får jag häva köpet om leveransen är försenad?',
      'Hur mycket får en hantverkare gå över ett ungefärligt pris?',
    ]

const REPO_URL = 'https://github.com/alexanderjonasson/consumer-rights-rag'

const LAW_NAMES: Record<string, string> = {
  '2022:260': 'Konsumentköplagen',
  '2005:59': 'Distansavtalslagen',
  '1985:716': 'Konsumenttjänstlagen',
}

// "sfs-2005-59.txt" -> "SFS 2005:59"; files without an SFS number keep their name
const sfsNumber = (filename: string) => {
  const match = /(\d{4})-(\d+)/.exec(filename)
  return match ? `${match[1]}:${match[2]}` : null
}
const sfsLabel = (filename: string) => {
  const sfs = sfsNumber(filename)
  return sfs ? `SFS ${sfs}` : filename
}
const lawName = (filename: string) => LAW_NAMES[sfsNumber(filename) ?? ''] ?? filename

// The law files wrap lines at about 60 characters; keep only paragraph breaks
const unwrap = (text: string) => text.replace(/(?<!\n)\n(?!\n)/g, ' ')

const formatScore = (score: number) => score.toFixed(2).replace('.', ',')

// fetch rejects with a TypeError when the server can't be reached at all
const errorMessage = (error: unknown) =>
  error instanceof TypeError
    ? 'Kunde inte nå tjänsten. Kontrollera anslutningen och försök igen.'
    : error instanceof Error
      ? error.message
      : String(error)

const App = () => {
  const [documents, setDocuments] = useState<DocumentOut[]>([])
  const [uploading, setUploading] = useState(false)
  // Separate from `error` so it shows next to the upload form, not above the answer
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState<AskOut | null>(null)
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // Shown in the library itself: api.ts words its 502-504 messages for /ask
  const [libraryFailed, setLibraryFailed] = useState(false)

  useEffect(() => {
    listDocuments()
      .then(setDocuments)
      .catch(() => setLibraryFailed(true))
  }, [])

  // The list of recorded questions is long, so the answer would show up below the screen
  const outcome = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (IS_DEMO && result) outcome.current?.scrollIntoView()
  }, [result])

  const runAsk = async (text: string) => {
    if (!text.trim() || asking) return
    setAsking(true)
    setError(null)
    setResult(null)
    try {
      setResult(await ask(text))
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setAsking(false)
    }
  }

  const handleAsk = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    void runAsk(question)
  }

  // Enter sends, Shift+Enter adds a line break. During IME composition Enter picks a
  // candidate word instead, so it must not send.
  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      void runAsk(question)
    }
  }

  const askExample = (example: string) => {
    setQuestion(example)
    void runAsk(example)
  }

  const handleUpload = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = event.currentTarget
    const file = new FormData(form).get('file')
    // With no file chosen the browser still sends an empty, nameless File
    if (!(file instanceof File) || file.name === '') {
      setUploadError('Välj en fil först.')
      return
    }
    setUploading(true)
    setUploadError(null)
    try {
      const uploaded = await uploadDocument(file)
      setDocuments((current) => [...current, uploaded])
      form.reset()
    } catch (e) {
      setUploadError(errorMessage(e))
    } finally {
      setUploading(false)
    }
  }

  return (
    <>
      <header className="masthead">
        <span className="wordmark">
          <span className="wordmark-mark" aria-hidden="true">
            §
          </span>
          Konsumenträtt
        </span>
        <span className="masthead-note">Utdrag ur svensk konsumentlag</span>
        <a href={REPO_URL}>Källkod på GitHub</a>
      </header>

      <main>
        <section className="ask" aria-labelledby="ask-heading">
          <h1 id="ask-heading">
            Vad säger <span className="marked">lagen</span> om ditt köp?
          </h1>
          <p className="lead">
            {IS_DEMO ? 'Välj en fråga.' : 'Fråga med egna ord.'} Svaret bygger bara på svensk
            konsumentlag och visar exakt vilka stycken det kommer ifrån.
          </p>

          {IS_DEMO && (
            <p className="demo-note">
              Det här är en demo med svar som Claude gav den {RECORDED_DATE}. De är inspelade och
              inte ändrade. Vill du ställa egna frågor kan du{' '}
              <a href={`${REPO_URL}#run-with-docker`}>köra projektet på din dator</a>.
            </p>
          )}

          {!IS_DEMO && (
            <form onSubmit={handleAsk} className="ask-form">
              <label htmlFor="question" className="visually-hidden">
                Din fråga
              </label>
              <textarea
                id="question"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={handleKeyDown}
                maxLength={2000}
                rows={2}
                placeholder="Skriv din fråga här"
              />
              <button type="submit" disabled={asking || !question.trim()}>
                {asking ? 'Söker…' : 'Fråga'}
              </button>
            </form>
          )}

          <div className="examples">
            <span id="examples-label">{IS_DEMO ? 'Inspelade frågor' : 'Prova till exempel'}</span>
            <ul aria-labelledby="examples-label">
              {EXAMPLES.map((example) => (
                <li key={example}>
                  <button type="button" onClick={() => askExample(example)} disabled={asking}>
                    {example}
                  </button>
                </li>
              ))}
            </ul>
            {IS_DEMO && (
              <p className="hint">
                De två sista visar var det tar stopp. Lagarna här handlar inte om flyg, och när
                svaren spelades in missade sökningen paragrafen som säger att varan ska levereras
                inom 30 dagar. Sedan dess har projektet en bättre sökmodell. I ett test med 30 nya
                frågor hittar den rätt stycke för <a href={`${REPO_URL}#evaluation`}>27 av dem</a>.
              </p>
            )}
          </div>
        </section>

        <div className="outcome" ref={outcome}>
          {/* Outside the polite region: an alert nested in aria-live can be read twice */}
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}

          <div aria-live="polite">
            {asking && (
              <div className="searching">
                <span className="searching-bar" aria-hidden="true" />
                Läser i lagtexterna…
              </div>
            )}

            {result && (
              <article className={result.status === 'answered' ? 'answer' : 'answer answer-empty'}>
                {IS_DEMO ? (
                  <h2 className="asked">{question}</h2>
                ) : (
                  <h2 className="visually-hidden">Svar</h2>
                )}
                <p className="answer-text">{result.answer}</p>
                {result.status === 'not_found' && (
                  <p className="hint">
                    Lagtexterna tar inte upp det här. Prova att fråga om köp, ångerrätt, reklamation
                    eller tjänster som reparationer och hantverk.
                  </p>
                )}
                {result.status === 'unsourced' && (
                  <p className="hint">Prova att ställa frågan på ett annat sätt.</p>
                )}

                {result.citations.length > 0 && (
                  <section className="sources" aria-labelledby="sources-heading">
                    <h3 id="sources-heading">Det här bygger svaret på</h3>
                    <ol>
                      {result.citations.map((c, index) => (
                        <li key={c.chunk_id} style={{ '--i': index } as CSSProperties}>
                          <details>
                            <summary>
                              <span className="source-law">{lawName(c.document)}</span>
                              <span className="source-meta">
                                {sfsLabel(c.document)}
                                {c.section && `, ${c.section}`}
                                {c.page !== null && `, sida ${c.page}`}, likhet {formatScore(c.score)}
                              </span>
                            </summary>
                            <blockquote>{unwrap(c.text)}</blockquote>
                          </details>
                        </li>
                      ))}
                    </ol>
                  </section>
                )}
              </article>
            )}
          </div>
        </div>

        <section className="library" aria-labelledby="docs-heading">
          <h2 id="docs-heading">Lagtexterna</h2>
          {libraryFailed ? (
            <p role="alert" className="error">
              Det gick inte att hämta lagtexterna. Ladda om sidan för att försöka igen.
            </p>
          ) : documents.length === 0 ? (
            <p className="muted">Inga lagtexter är inlästa än. Ladda upp en nedan.</p>
          ) : (
            <ul className="documents">
              {documents.map((d) => (
                <li key={d.id}>
                  <span className="sfs">{sfsLabel(d.filename)}</span>
                  <span>{lawName(d.filename)}</span>
                  <span className="muted">{d.chunk_count} stycken</span>
                </li>
              ))}
            </ul>
          )}

          {!IS_DEMO && (
            <details className="upload">
              <summary>Lägg till en egen lagtext</summary>
              <form onSubmit={handleUpload} className="upload-form">
                <label htmlFor="file">PDF eller textfil</label>
                <input id="file" name="file" type="file" accept=".pdf,.txt" />
                <button type="submit" disabled={uploading}>
                  {uploading ? 'Laddar upp…' : 'Ladda upp'}
                </button>
                {uploadError && (
                  <p role="alert" className="error">
                    {uploadError}
                  </p>
                )}
              </form>
            </details>
          )}
        </section>
      </main>

      <footer>
        Svaren är inte juridisk rådgivning. För hjälp i ett eget ärende, vänd dig till{' '}
        <a href="https://www.konsumentverket.se/">Konsumentverket</a>.
      </footer>
    </>
  )
}

export default App
