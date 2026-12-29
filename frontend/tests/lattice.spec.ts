import { expect, test, type Page } from '@playwright/test'
import type { Certificate, Proof } from '../app/logic'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const variable = (page: Page, name: string) => page.getByRole('combobox', { name, exact: true })

async function openLattice(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('table', { name: 'Trusts' })).toBeVisible()
  await button(page, 'Examples').click()
  const response = page.waitForResponse('**/api/prove')
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Lattice distributivity/ })
    .click()
  const result: Proof = await (await response).json()
  await expect(page.getByRole('img', { name: /Hasse diagram/ })).toBeVisible()
  return result
}

test('trace every failure through the returned lattice and export the original model', async ({
  page,
}) => {
  const { counterexample } = await openLattice(page)
  const { size, functions } = counterexample!.model
  expect(size).toBe(5)
  for (const { name, values } of functions) {
    const cells = page.getByRole('table', { name }).getByRole('cell')
    await expect(cells).toHaveText(values.map(String))
  }

  const lookup = (name: string, x: number, y: number) =>
    functions.find((f) => f.name === name)!.values[x * size + y]
  const failures = []
  for (let x = 0; x < size; x++) {
    for (let y = 0; y < size; y++) {
      for (let z = 0; z < size; z++) {
        const yz = lookup('join', y, z)
        const xy = lookup('meet', x, y)
        const xz = lookup('meet', x, z)
        const left = lookup('meet', x, yz)
        const right = lookup('join', xy, xz)
        if (left !== right) failures.push({ x, y, z, yz, xy, xz, left, right })
      }
    }
  }
  expect(failures.length).toBeGreaterThan(0)
  await expect(page.locator('.verdict')).toContainText(`${failures.length} of 125 triples`)
  for (const { x, y, z, yz, xy, xz, left, right } of failures) {
    await expect(page.locator('.terms code')).toHaveText([
      `${x} ∧ (${y} ∨ ${z}) = ${x} ∧ ${yz} = ${left}`,
      `(${x} ∧ ${y}) ∨ (${x} ∧ ${z}) = ${xy} ∨ ${xz} = ${right}`,
    ])
    await expect(page.locator('output')).toHaveText(`${left} ≠ ${right}`)
    await expect(page.locator('.hasse .lhs')).toHaveText(String(left))
    await expect(page.locator('.hasse .rhs')).toHaveText(String(right))
    await button(page, 'Next failure').click()
  }
  for (const name of ['x', 'y', 'z']) await variable(page, name).selectOption('3')
  await expect(page.locator('output')).toHaveText('3 = 3')
  await expect(page.locator('td.both')).toHaveText(['3', '3'])
  await expect(page.locator('.checks strong')).toHaveText([...Array(9).fill('True'), 'False'])

  const download = page.waitForEvent('download')
  await button(page, 'Save JSON').click()
  const { readFile } = await import('node:fs/promises')
  const input = await readFile(await (await download).path(), 'utf8')
  expect(JSON.parse(input)).toEqual(counterexample)
  const { execFileSync } = await import('node:child_process')
  execFileSync('python', ['../backend/verify_model.py'], { input })
  await page.getByRole('textbox', { name: 'Hypothesis' }).fill('false')
  await expect(page.locator('.lattice')).toHaveCount(0)
  await expect(button(page, 'Save JSON')).toHaveCount(0)
})

test('draw a differently labelled diamond from its tables on a narrow phone', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 844 })
  const proof = await openLattice(page)
  const diagram = page.getByRole('img', { name: /Hasse diagram/ })
  await expect(diagram).toBeInViewport()
  const model = proof.counterexample!.model
  const domain = [0, 1, 2, 3, 4]
  const bottom = 4
  const top = 2
  model.functions.reverse()
  for (const table of model.functions) {
    const [identity, bound] = table.name === 'meet' ? [top, bottom] : [bottom, top]
    table.values = domain.flatMap((a) =>
      domain.map((b) => (a === b || b === identity ? a : a === identity ? b : bound)),
    )
  }
  await page.route('**/api/prove', (route) => route.fulfill({ json: proof }), { times: 1 })
  await button(page, 'Run proof').click()
  await expect(page.locator('.verdict')).toContainText('6 of 125 triples')
  await expect(diagram.locator('line')).toHaveCount(6)
  await expect(diagram).toHaveAccessibleName(/2 covers 0.*0 covers 4/)
  await expect(page.locator('output')).toHaveText('0 ≠ 4')
  await variable(page, 'y').selectOption('0')
  await expect(page.locator('output')).toHaveText('0 = 0')
  await button(page, 'Next failure').click()
  await expect(page.locator('output')).toHaveText('0 ≠ 4')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
  await button(page, 'Examples').click()
  await page
    .getByRole('dialog')
    .getByRole('button', { name: /Socrates/ })
    .click()
  await expect(page.getByRole('heading', { name: 'Proved' })).toBeVisible()
  await expect(diagram).toHaveCount(0)
})

test('withhold a stale or malformed lattice certificate', async ({ page }) => {
  const proof = await openLattice(page)
  const mutations: ((c: Certificate) => void)[] = [
    (c) => (c.hypothesis = 'false'),
    (c) => c.model.functions[0].values.pop(),
    (c) => (c.model.functions[0].values[0] = 1),
  ]
  for (const mutate of mutations) {
    const bad = structuredClone(proof)
    mutate(bad.counterexample!)
    await page.route('**/api/prove', (route) => route.fulfill({ json: bad }), { times: 1 })
    const response = page.waitForResponse('**/api/prove')
    await button(page, 'Run proof').click()
    await response
    await expect(page.getByText('Couldn’t verify this model')).toBeVisible()
    await expect(page.locator('.lattice')).toHaveCount(0)
    await expect(button(page, 'Save JSON')).toHaveCount(0)
  }
})
