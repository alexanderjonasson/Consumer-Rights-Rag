import { expect, test } from '@playwright/test'

test('asking a question shows the answer and an expandable source', async ({ page }) => {
  // Mock the backend: no database, no Claude call, no cost
  await page.route('**/api/documents', (route) =>
    route.fulfill({ json: [{ id: 1, filename: 'sfs-2005-59.txt', chunk_count: 52 }] }),
  )
  await page.route('**/api/ask', (route) =>
    route.fulfill({
      json: {
        answer: 'Du har 14 dagars ångerrätt.',
        citations: [
          {
            document: 'sfs-2005-59.txt',
            chunk_id: 7,
            page: null,
            text: 'Konsumenten har rätt att frånträda avtalet (ångerrätt)',
            score: 0.87,
          },
        ],
      },
    }),
  )

  await page.goto('/')
  await expect(page.getByText('sfs-2005-59.txt (52 stycken)')).toBeVisible()

  await page.getByLabel('Din fråga').fill('Hur länge har jag ångerrätt?')
  await page.getByRole('button', { name: 'Fråga' }).click()

  await expect(page.getByText('Du har 14 dagars ångerrätt.')).toBeVisible()
  const source = page.getByText('Konsumenten har rätt att frånträda avtalet')
  await expect(source).toBeHidden()
  await page.getByText('sfs-2005-59.txt (likhet 0.87)').click()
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

  await expect(page.getByRole('alert')).toHaveText('ANTHROPIC_API_KEY is not set')
})
