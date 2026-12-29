import { expect, test, type Page } from '@playwright/test'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const field = (page: Page, name: string) => page.getByRole('textbox', { name, exact: true })
const proved = (page: Page) => page.getByRole('heading', { name: 'Proved', exact: true })

async function launch(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Counterexample' })).toBeVisible()
  await button(page, 'Examples').click()
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Socrates/ })
    .click()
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
  await expect(page.getByRole('dialog')).toContainText('up to eight objects')
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('separate an invalid term, a function counterexample, and a proof', async ({ page }) => {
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
  await expect(page.getByRole('heading', { name: 'Counterexample' })).toBeVisible()
  await page.getByRole('combobox').selectOption('breadth_first')
  await expect(page.getByRole('heading', { name: 'Counterexample' })).toHaveCount(0)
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
  await expect(page.getByRole('heading', { name: 'Counterexample' })).toBeVisible()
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

test('typing after replacing a selection stays before the rest of the formula', async ({
  page,
}) => {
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
    ['Missing premise', 'Counterexample'],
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

test('inspect a witness, recheck edits, export and prove the converse', async ({ page }) => {
  await page.goto('/')
  const save = button(page, 'Save JSON')
  const cell = button(page, 'Trusts(0, 1)')
  await expect(cell).toHaveAttribute('aria-pressed', 'false')
  await expect(page.locator('.checks > div').last()).toContainText('False')
  const download = page.waitForEvent('download')
  await save.click()
  const file = await download
  expect(file.suggestedFilename()).toEqual('counterexample.json')
  const { readFile } = await import('node:fs/promises')
  const report = JSON.parse(await readFile(await file.path(), 'utf8'))
  expect(report.axioms).toEqual(['forall x exists y Trusts(x,y)'])
  expect(report.hypothesis).toEqual('exists y forall x Trusts(x,y)')
  expect(report.model.predicates[0].values).toEqual([true, false, false, true])
  await cell.click()
  await expect(page.getByText(/hypothesis holds in this model/)).toBeVisible()
  await expect(save).toHaveCount(0)
  await expect(page.locator('.checks > div').last()).toContainText('True')
  await button(page, 'Reset').click()
  await button(page, 'Trusts(0, 0)').click()
  await expect(page.getByText(/Axiom 1 is false/)).toBeVisible()
  await expect(save).toHaveCount(0)
  await button(page, 'Check converse').click()
  await expect(proved(page)).toBeVisible()
  await expect(field(page, 'Hypothesis')).toHaveValue(report.axioms[0])
  await button(page, 'Check converse').click()
  await expect(save).toBeVisible()
})

test('failed edits keep the last checked model', async ({ page }) => {
  await page.goto('/')
  await page.route('**/api/evaluate', (route) => route.abort(), { times: 1 })
  const cell = button(page, 'Trusts(0, 1)')
  await cell.click()
  await expect(page.getByRole('alert').filter({ hasText: 'previous model' })).toBeVisible()
  await expect(cell).toHaveAttribute('aria-pressed', 'false')
  for (const width of [320, 390, 900, 1380]) {
    await page.setViewportSize({ width, height: 820 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  }
})

test('find and edit a four-object model, then exceed the table limit', async ({ page }) => {
  await page.goto('/')
  await field(page, 'Axiom 1').fill('P(A) and not P(B) and not P(C) and Q(B) and not Q(C)')
  await field(page, 'Hypothesis').fill('false')
  await button(page, 'Run proof').click()
  await expect(page.locator('.domain')).toContainText('{0, 1, 2}')
  await field(page, 'Axiom 1').fill(
    'P(A) and not P(B) and not P(C) and Q(B) and not Q(C) and Q(A) and P(D) and not Q(D)',
  )
  await button(page, 'Run proof').click()
  await expect(page.locator('.domain')).toContainText('{0, 1, 2, 3}')
  await expect(button(page, 'Save JSON')).toBeVisible()
  await button(page, 'P(3)').click()
  await expect(page.getByText(/Axiom 1 is false/)).toBeVisible()
  await expect(button(page, 'Save JSON')).toHaveCount(0)
  await button(page, 'Reset').click()
  await expect(button(page, 'Save JSON')).toBeVisible()

  // P forces two objects. R alone then needs 2^7 entries.
  await field(page, 'Axiom 1').fill('P(A) and not P(B)')
  await field(page, 'Hypothesis').fill('R(A,A,A,A,A,A,A)')
  await button(page, 'Run proof').click()
  await expect(page.getByRole('heading', { name: 'Unknown' })).toBeVisible()
  await expect(page.locator('.verdict')).toContainText('128 entries')
  await expect(button(page, 'Save JSON')).toHaveCount(0)
})

test('reverse a link in Four seats on a narrow phone', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 844 })
  await page.goto('/')
  await button(page, 'Examples').click()
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Four seats/ })
    .click()
  const seats = page.getByRole('table', { name: 'Next' })
  await expect(seats.getByRole('button', { pressed: true })).toHaveCount(4)
  await expect(button(page, 'Next(0, 1)')).toHaveAttribute('aria-pressed', 'true')
  const reverse = button(page, 'Next(1, 0)')
  await expect(reverse).toHaveAttribute('aria-pressed', 'false')
  await reverse.click()
  await expect(page.locator('.checks strong')).toHaveText(['True', 'True', 'True'])
  await expect(button(page, 'Save JSON')).toHaveCount(0)
  await button(page, 'Reset').click()
  await expect(page.locator('.checks strong')).toHaveText(['True', 'True', 'False'])
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
})

test.describe('eight-object relation', () => {
  test.use({ hasTouch: true })

  test('scroll to the last column on a phone and recheck a tap', async ({ page }) => {
    await page.goto('/')
    const names = [...'ABCDEFGH']
    const pairs = names.flatMap((x, i) => names.slice(i + 1).map((y) => `${x} != ${y}`))
    await field(page, 'Axiom 1').fill(pairs.join(' and '))
    await field(page, 'Hypothesis').fill('Edge(H,H)')
    await button(page, 'Run proof').click()
    const grid = page.getByRole('table', { name: 'Edge' })
    const cell = button(page, 'Edge(7, 7)')
    await expect(grid.getByRole('button')).toHaveCount(64)
    await expect(cell).toHaveAttribute('aria-pressed', 'false')
    await grid.scrollIntoViewIfNeeded()
    await expect(cell).toBeInViewport({ ratio: 1 })

    await page.setViewportSize({ width: 320, height: 844 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
    await button(page, 'Edge(7, 0)').scrollIntoViewIfNeeded()
    await expect(cell).not.toBeInViewport()
    await cell.scrollIntoViewIfNeeded()
    await expect(cell).toBeInViewport({ ratio: 1 })
    await expect(grid.getByRole('rowheader', { name: 'x = 7' })).toBeInViewport({ ratio: 1 })
    const bounds = await cell.boundingBox()
    expect(bounds?.width).toBeGreaterThanOrEqual(44)
    expect(bounds?.height).toBeGreaterThanOrEqual(44)
    await cell.tap()
    await expect(cell).toHaveAttribute('aria-pressed', 'true')
    await expect(page.locator('.checks strong')).toHaveText(['True', 'True'])
    await expect(button(page, 'Save JSON')).toHaveCount(0)
    await button(page, 'Reset').tap()
    await expect(cell).toHaveAttribute('aria-pressed', 'false')
    await expect(button(page, 'Save JSON')).toBeVisible()
  })
})

test('substitute equals, then remove the identity and inspect the counterexample', async ({
  page,
}) => {
  await launch(page)
  await button(page, 'Examples').click()
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Two names/ })
    .click()
  await page
    .getByRole('button', { name: /Equality rule/ })
    .first()
    .click()
  await expect(page.getByText('Built-in equality rule')).toBeVisible()
  await expect(page.getByText(/Substitution in Signed/)).toBeVisible()
  await field(page, 'Axiom 1').fill('Ada != Editor')
  await button(page, 'Run proof').click()
  await expect(page.locator('.domain')).toContainText('Ada = 0')
  await expect(page.locator('.domain')).toContainText('Editor = 1')
  await expect(button(page, 'Signed(0)')).toHaveAttribute('aria-pressed', 'true')
  await expect(button(page, 'Signed(1)')).toHaveAttribute('aria-pressed', 'false')
  await page.setViewportSize({ width: 320, height: 820 })
  await button(page, 'Examples').click()
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Two roles/ })
    .click()
  await expect(page.locator('.domain')).toContainText('{0, 1, 2}')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
  await expect(button(page, 'Host(2)')).toHaveAttribute('aria-pressed', 'true')
  await expect(button(page, 'Speaker(2)')).toHaveAttribute('aria-pressed', 'false')
  await button(page, 'Host(2)').click()
  await expect(page.getByText(/hypothesis holds in this model/)).toBeVisible()
  await expect(page.locator('.checks strong')).toHaveText(['True', 'True', 'True', 'True'])
})

test('adding a friendship completes a triangle at dinner', async ({ page }) => {
  await launch(page)
  await button(page, 'Examples').click()
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Dinner for five/ })
    .click()
  await expect(page.locator('.domain')).toContainText('{0, 1, 2, 3, 4}')
  await expect(page.locator('.checks strong')).toHaveText(['True', 'True', 'True', 'False'])
  await button(page, 'Edge(0, 1)').click()
  await expect(page.getByText(/Axiom 2 is false/)).toBeVisible()
  await button(page, 'Edge(1, 0)').click()
  await expect(page.locator('.checks strong')).toHaveText(['True', 'True', 'True', 'True'])
  await expect(button(page, 'Save JSON')).toHaveCount(0)
})
