import { expect, test } from '@playwright/test'

test('asking a question shows the answer and an expandable source', async ({ page }) => {
  // Mock the backend: no database, no Claude call, no cost
  await page.route('**/api/documents', (route) =>
    route.fulfill({ json: [{ id: 1, filename: 'sfs-2005-59.txt', chunk_count: 52 }] }),
  )
  await page.route('**/api/ask', (route) =>
    route.fulfill({
      json: {
        status: 'answered',
        answer: 'Du har 14 dagars ångerrätt.',
        citations: [
          {
            document: 'sfs-2005-59.txt',
            chunk_id: 7,
            page: null,
            section: '2 kap. 10 §',
            text: 'Konsumenten har rätt att frånträda avtalet (ångerrätt)',
            score: 0.87,
          },
        ],
      },
    }),
  )

  await page.goto('/')
  const library = page.getByRole('region', { name: 'Lagtexterna' })
  await expect(library.getByText('SFS 2005:59')).toBeVisible()
  await expect(library.getByText('52 stycken')).toBeVisible()

  await page.getByLabel('Din fråga').fill('Hur länge har jag ångerrätt?')
  await page.getByRole('button', { name: 'Fråga' }).click()

  await expect(page.getByText('Du har 14 dagars ångerrätt.')).toBeVisible()
  const source = page.getByText('Konsumenten har rätt att frånträda avtalet')
  await expect(source).toBeHidden()
  const sources = page.getByRole('region', { name: 'Det här bygger svaret på' })
  await expect(sources.getByText('SFS 2005:59, 2 kap. 10 §, likhet 0,87')).toBeVisible()
  await sources.getByText('Distansavtalslagen').click()
  await expect(source).toBeVisible()
})

test('a backend error is shown to the user', async ({ page }) => {
  await page.route('**/api/documents', (route) => route.fulfill({ json: [] }))
  await page.route('**/api/ask', (route) =>
    route.fulfill({ status: 503, json: { detail: 'ANTHROPIC_API_KEY is not set' } }),
  )

  await page.goto('/')
  await page.getByLabel('Din fråga').fill('Hej?')
  await page.getByRole('button', { name: 'Fråga' }).click()

  await expect(page.getByRole('alert')).toHaveText('Frågetjänsten är inte igång just nu.')
})

test('a failed document list is reported in the library, not as an empty library', async ({ page }) => {
  await page.route('**/api/documents', (route) => route.fulfill({ status: 502, body: '' }))

  await page.goto('/')

  const library = page.getByRole('region', { name: 'Lagtexterna' })
  await expect(library.getByRole('alert')).toHaveText(
    'Det gick inte att hämta lagtexterna. Ladda om sidan för att försöka igen.',
  )
  await expect(page.getByText('Inga lagtexter är inlästa än')).toHaveCount(0)
  await expect(page.getByText('Det gick inte att ta fram ett svar')).toHaveCount(0)
})

test('a question the laws do not cover gets a hint instead of sources', async ({ page }) => {
  await page.route('**/api/documents', (route) => route.fulfill({ json: [] }))
  await page.route('**/api/ask', (route) =>
    route.fulfill({ json: { status: 'not_found', answer: 'Det hittades inte i dokumenten.', citations: [] } }),
  )

  await page.goto('/')
  await page.getByLabel('Din fråga').fill('Vad kostar en hyreslägenhet i Malmö?')
  await page.getByRole('button', { name: 'Fråga', exact: true }).click()

  await expect(page.getByText('Det hittades inte i dokumenten.')).toBeVisible()
  await expect(page.getByText('Lagtexterna tar inte upp det här.')).toBeVisible()
  await expect(page.getByRole('region', { name: 'Det här bygger svaret på' })).toHaveCount(0)
})

test('an answer without a source is withheld and says why', async ({ page }) => {
  await page.route('**/api/documents', (route) => route.fulfill({ json: [] }))
  const answer = 'Svaret visas inte, eftersom det saknar källa i lagtexterna.'
  await page.route('**/api/ask', (route) =>
    route.fulfill({ json: { status: 'unsourced', answer, citations: [] } }),
  )

  await page.goto('/')
  await page.getByLabel('Din fråga').fill('Hur lång är garantin?')
  await page.getByRole('button', { name: 'Fråga', exact: true }).click()

  await expect(page.getByText(answer)).toBeVisible()
  await expect(page.getByText('Prova att ställa frågan på ett annat sätt.')).toBeVisible()
  await expect(page.getByText('Lagtexterna tar inte upp det här.')).toHaveCount(0)
})

test('an example question is asked with one click', async ({ page }) => {
  await page.route('**/api/documents', (route) => route.fulfill({ json: [] }))
  const question = 'Vem betalar returfrakten om jag ångrar ett köp på nätet?'
  let asked = ''
  await page.route('**/api/ask', (route) => {
    asked = (route.request().postDataJSON() as { question: string }).question
    return route.fulfill({ json: { status: 'answered', answer: 'Du har 14 dagars ångerrätt.', citations: [] } })
  })

  await page.goto('/')
  await page.getByRole('button', { name: question }).click()

  await expect(page.getByText('Du har 14 dagars ångerrätt.')).toBeVisible()
  expect(asked).toBe(question)
  await expect(page.getByLabel('Din fråga')).toHaveValue(asked)
})

test('status and error messages sit in a single live region each', async ({ page }) => {
  // A role=status/alert inside an aria-live container can be announced twice
  const nested = page.locator('[aria-live] [role="status"], [aria-live] [role="alert"]')
  await page.route('**/api/documents', (route) => route.fulfill({ json: [] }))
  let release = () => {}
  const held = new Promise<void>((resolve) => (release = resolve))
  await page.route('**/api/ask', async (route) => {
    await held
    return route.fulfill({ status: 502, json: { detail: 'The language model could not answer' } })
  })

  await page.goto('/')
  await page.getByLabel('Din fråga').fill('Hej?')
  await page.getByRole('button', { name: 'Fråga', exact: true }).click()
  await expect(page.getByText('Läser i lagtexterna…')).toBeVisible()
  await expect(nested).toHaveCount(0)

  release()
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(nested).toHaveCount(0)
})

test('an upload error is shown next to the upload form', async ({ page }) => {
  await page.route('**/api/documents', (route) =>
    route.request().method() === 'POST'
      ? route.fulfill({ status: 415, json: { detail: 'only .pdf and .txt files are supported' } })
      : route.fulfill({ json: [] }),
  )

  await page.goto('/')
  await page.getByText('Lägg till en egen lagtext').click()
  await page.getByLabel('PDF eller textfil').setInputFiles({
    name: 'notes.docx',
    mimeType: 'application/octet-stream',
    buffer: Buffer.from('hej'),
  })
  await page.getByRole('button', { name: 'Ladda upp' }).click()

  const upload = page.getByRole('group').filter({ hasText: 'Lägg till en egen lagtext' })
  await expect(upload.getByRole('alert')).toHaveText('Bara PDF- och textfiler kan laddas upp.')
})

test('uploading without a file asks the user to choose one', async ({ page }) => {
  await page.route('**/api/documents', (route) => route.fulfill({ json: [] }))

  await page.goto('/')
  await page.getByText('Lägg till en egen lagtext').click()
  await page.getByRole('button', { name: 'Ladda upp' }).click()

  await expect(page.getByRole('alert')).toHaveText('Välj en fil först.')
})

test('Enter that confirms an IME composition does not send the question', async ({ page }) => {
  await page.route('**/api/documents', (route) => route.fulfill({ json: [] }))
  let asks = 0
  await page.route('**/api/ask', (route) => {
    asks += 1
    return route.fulfill({ json: { status: 'answered', answer: 'Svar.', citations: [] } })
  })

  await page.goto('/')
  const field = page.getByLabel('Din fråga')
  await field.fill('ångerrätt')
  await field.dispatchEvent('keydown', { key: 'Enter', isComposing: true })
  await expect(page.getByText('Svar.')).toHaveCount(0)
  expect(asks).toBe(0)

  await field.press('Enter')
  await expect(page.getByText('Svar.')).toBeVisible()
  expect(asks).toBe(1)
})
