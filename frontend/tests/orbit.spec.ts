import { execFileSync } from 'node:child_process'
import { readFile } from 'node:fs/promises'
import { expect, test, type Page } from '@playwright/test'
import type { Certificate, Proof } from '../app/logic'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const diagram = (page: Page) => page.getByRole('img', { name: /Orbit from A/ })

async function openOrbit(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('table', { name: 'Trusts' })).toBeVisible()
  await button(page, 'Examples').click()
  const response = page.waitForResponse('**/api/prove')
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Nine steps home/ })
    .click()
  const result: Proof = await (await response).json()
  await expect(diagram(page)).toBeVisible()
  return result
}

test('trace the nine-step return, verify its model and prove the converse', async ({ page }) => {
  const { counterexample } = await openOrbit(page)
  const { size, constants, functions } = counterexample!.model
  expect(size).toBe(9)
  const next = functions[0].values
  const table = page.getByRole('table', { name: 'next' })
  await expect(table.getByRole('cell')).toHaveText(next.map(String))
  const forward = button(page, 'Next step')
  const back = button(page, 'Previous step')
  await expect(page.getByText('Step 3 of 9')).toBeVisible()
  for (let i = 0; i < 3; i++) await back.click()
  await expect(back).toBeDisabled()
  await expect(page.locator('output')).toHaveText(`A = ${constants.A}`)
  let point = constants.A
  for (let step = 1; step <= 9; step++) {
    await forward.click()
    await expect(page.locator('output')).toHaveText(`next(${point}) = ${next[point]}`)
    await expect(diagram(page).locator('.visited')).toHaveCount(step)
    await expect(table.locator('.active')).toHaveText([String(point), String(next[point])])
    point = next[point]
    expect(point === constants.A).toBe(step === 9)
  }
  await expect(forward).toBeDisabled()
  await expect(page.locator('.checks strong')).toHaveText(['True', 'False'])
  const download = page.waitForEvent('download')
  await button(page, 'Save JSON').click()
  const input = await readFile(await (await download).path(), 'utf8')
  expect(JSON.parse(input)).toEqual(counterexample)
  execFileSync('python', ['../backend/verify_model.py'], { input })

  await button(page, 'Check converse').click()
  await expect(page.getByRole('heading', { name: 'Proved' })).toBeVisible()
  await expect(diagram(page)).toHaveCount(0)
  await expect(button(page, 'Save JSON')).toHaveCount(0)
  const axiom = page.getByRole('textbox', { name: 'Axiom 1' })
  const goal = page.getByRole('textbox', { name: 'Hypothesis' })
  await expect(axiom).toHaveValue(counterexample!.hypothesis)
  await expect(goal).toHaveValue(counterexample!.axioms[0])
  await axiom.fill(await goal.inputValue())
  await button(page, 'Run proof').click()
  await expect(page.getByRole('heading', { name: 'Proved' })).toBeVisible()
})

test('jump between the claims on a relabelled orbit at phone and desktop widths', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 844 })
  const proof = await openOrbit(page)
  await expect(diagram(page)).toBeInViewport({ ratio: 1 })
  const { constants, functions } = proof.counterexample!.model
  const path = [5, 7, 3, 8, 0, 6, 2, 1, 4, 5]
  constants.A = path[0]
  for (let i = 0; i < 9; i++) functions[0].values[path[i]] = path[i + 1]
  await page.route('**/api/prove', (route) => route.fulfill({ json: proof }), { times: 1 })
  await button(page, 'Run proof').click()
  await expect(diagram(page)).toHaveAccessibleName(`Orbit from A. ${path.join(' → ')}`)
  await expect(diagram(page).locator('text')).toHaveText(path.slice(0, 9).map(String))
  const three = page.getByRole('button', { name: /Hypothesis · 3 steps/ })
  const nine = page.getByRole('button', { name: /Axiom · 9 steps/ })
  await expect(three).toContainText('8 ≠ A')
  await expect(nine).toContainText('5 = A')
  for (const width of [320, 390, 900, 1380]) {
    await page.setViewportSize({ width, height: 844 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
    await nine.click()
    await expect(page.locator('output')).toHaveText('next(4) = 5')
    await three.click()
    await expect(page.locator('output')).toHaveText('next(3) = 8')
  }
})

test('withhold stale, incomplete and non-refuting orbits', async ({ page }) => {
  const proof = await openOrbit(page)
  const mutations: ((c: Certificate) => void)[] = [
    (c) => (c.axioms[0] = 'true'),
    (c) => c.model.functions[0].values.pop(),
    (c) => c.model.functions[0].values.fill(c.model.constants.A),
    (c) => c.model.functions[0].values.fill((c.model.constants.A + 1) % c.model.size),
  ]
  for (const mutate of mutations) {
    const invalid = structuredClone(proof)
    mutate(invalid.counterexample!)
    await page.route('**/api/prove', (route) => route.fulfill({ json: invalid }), { times: 1 })
    const response = page.waitForResponse('**/api/prove')
    await button(page, 'Run proof').click()
    await response
    await expect(page.getByText('Couldn’t verify this model')).toBeVisible()
    await expect(diagram(page)).toHaveCount(0)
    await expect(button(page, 'Save JSON')).toHaveCount(0)
  }
})
