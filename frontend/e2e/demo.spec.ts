import { expect, test } from '@playwright/test'
import demo from '../src/demo.json' with { type: 'json' }

// The public demo has no backend, so any request to /api is a fault
test('the demo shows recorded answers without calling the backend', async ({ page }) => {
  const calls: string[] = []
  page.on('request', (request) => {
    if (new URL(request.url()).pathname.startsWith('/api/')) calls.push(request.url())
  })

  await page.goto('/')
  await expect(page.getByText(`Det här är en demo med svar som Claude gav den ${demo.recorded}`)).toBeVisible()
  await expect(page.getByLabel('Din fråga')).toHaveCount(0)
  await expect(page.getByText('Lägg till en egen lagtext')).toHaveCount(0)
  await expect(page.getByRole('region', { name: 'Lagtexterna' }).getByText('SFS 2005:59')).toBeVisible()

  for (const { question, answer, citations } of demo.answers) {
    await page.getByRole('button', { name: question }).click()
    await expect(page.locator('.answer-text')).toHaveText(answer)
    await expect(page.locator('.sources li')).toHaveCount(citations.length)
  }
  expect(calls).toEqual([])
})
