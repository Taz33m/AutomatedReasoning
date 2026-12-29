import { expect, test, type Page } from '@playwright/test'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const field = (page: Page, name: string) => page.getByRole('textbox', { name, exact: true })
const proved = (page: Page) => page.getByRole('heading', { name: 'Proved', exact: true })

async function launch(page: Page) {
  await page.goto('/')
  await expect(proved(page)).toBeVisible()
}

test('replay a resolution and jump to its parents', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await launch(page)
  await expect(page.getByRole('listitem')).toHaveCount(5)
  await expect(page.getByText('x ↦ Socrates')).toBeVisible()
  await expect(page.getByText('Cancel Human(Socrates) and ¬Human(Socrates).')).toBeVisible()
  await button(page, 'Step 1').click()
  await expect(page.getByText('Source axiom')).toBeVisible()
  await page.getByRole('button', { name: /Empty clause/ }).click()
  await expect(page.getByText(/No literal remains/)).toBeVisible()
  await button(page, 'Trace').click()
  await expect(page.locator('pre')).toContainText('Resolution (3, 4)')
  await button(page, 'Copy trace').click()
  await expect(page.getByText('Copied')).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toEqual(
    await page.locator('pre').textContent(),
  )
  await button(page, 'Steps').click()
  await page.getByRole('button', { name: /Syntax/ }).click()
  await expect(page.getByRole('dialog')).toContainText('Free variables')
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('separate an invalid term, a failed search, and a proof', async ({ page }) => {
  await launch(page)
  await page.getByRole('button', { name: /New/ }).click()
  await expect(proved(page)).toHaveCount(0)
  await field(page, 'Axiom 1').fill('P(f(A))')
  await field(page, 'Hypothesis').fill('P(f(B)) extra')
  await button(page, 'Run proof').click()
  await expect(page.getByRole('alert').filter({ hasText: 'Unexpected' })).toContainText(
    'Character 9',
  )
  await expect(field(page, 'Hypothesis')).toBeFocused()
  await field(page, 'Hypothesis').fill('P(f(B))')
  await field(page, 'Hypothesis').press('Control+Enter')
  await expect(page.getByRole('heading', { name: 'Unknown' })).toBeVisible()
  await page.getByRole('combobox').selectOption('breadth_first')
  await expect(page.getByRole('heading', { name: 'Unknown' })).toHaveCount(0)
  await field(page, 'Hypothesis').fill('P(f(A))')
  await button(page, 'Run proof').click()
  await expect(proved(page)).toBeVisible()
  await expect(page.locator('footer')).toContainText('Breadth first')
})

test('edit a problem while a proof is in flight, then retry a network failure', async ({
  page,
}) => {
  await launch(page)
  let release: () => void
  const delayed = new Promise<void>((resolve) => {
    release = resolve
  })
  await page.route(
    '**/api/prove',
    async (route) => {
      const response = await route.fetch()
      await delayed
      await route.fulfill({ response })
    },
    { times: 1 },
  )
  const started = page.waitForRequest('**/api/prove')
  await button(page, 'Run proof').click()
  await started
  await field(page, 'Hypothesis').fill('Mortal(Plato)')
  release!()
  await expect(page.getByText('Ready to run')).toBeVisible()
  await page.route('**/api/prove', (route) => route.abort(), { times: 1 })
  await button(page, 'Run proof').click()
  await expect(page.getByText('Prover unavailable')).toBeVisible()
  await expect(proved(page)).toHaveCount(0)
  await button(page, 'Retry').click()
  await expect(page.getByRole('heading', { name: 'Unknown' })).toBeVisible()
})

test('insert a logical symbol and prove a tautology with no axioms', async ({ page }) => {
  await launch(page)
  await button(page, 'Add axiom').click()
  await expect(field(page, 'Axiom 3')).toBeFocused()
  for (const n of [3, 2, 1]) await button(page, `Remove axiom ${n}`).click()
  const goal = field(page, 'Hypothesis')
  await goal.fill('P')
  await button(page, 'Insert or').click()
  await goal.pressSequentially('not P')
  await expect(goal).toHaveValue('P ∨ not P')
  await button(page, 'Run proof').click()
  await expect(proved(page)).toBeVisible()
})

test('typing after replacing a selection stays before the rest of the formula', async ({ page }) => {
  await launch(page)
  const goal = field(page, 'Hypothesis')
  await goal.fill('P and Q')
  await goal.evaluate((el: HTMLTextAreaElement) => el.setSelectionRange(1, 6))
  await button(page, 'Insert or').click()
  await page.keyboard.type('not ')
  await expect(goal).toBeFocused()
  await expect(goal).toHaveValue('P ∨ not Q')
})

test('explore examples and inspect conflicting axioms at phone widths', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await launch(page)
  for (const [name, result] of [
    ['Family tree', 'Proved'],
    ['Missing premise', 'Unknown'],
    ['Conflicting axioms', 'Conflicting axioms'],
  ]) {
    await button(page, 'Examples').click()
    await page
      .getByRole('dialog')
      .getByRole('button', { name: new RegExp(name) })
      .click()
    await expect(
      page.getByRole('region', { name: 'Result' }).getByRole('heading', { name: result }),
    ).toBeVisible()
    for (const width of [320, 390, 900]) {
      await page.setViewportSize({ width, height: 844 })
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
    }
    await page.setViewportSize({ width: 390, height: 844 })
  }
  await expect(page.getByText(/axioms alone contradict/)).toBeVisible()
  await expect(page.getByText('Negated hypothesis')).toHaveCount(0)
})
