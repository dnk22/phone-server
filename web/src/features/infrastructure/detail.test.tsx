import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { expect, it } from 'vitest'
import { render } from 'vitest-browser-react'
import { page } from 'vitest/browser'
import { Detail } from './detail'
import { metric, type Node, state } from './nodes'

const node: Node = {
  device_id: 'device-' + 'a'.repeat(20),
  name: 'Test',
  online: true,
  stale: false,
  snapshot: null,
  last_seen: null,
  revoked_at: null,
}

async function detail(input: Node, permissions: string[]) {
  const client = new QueryClient({
    defaultOptions: { queries: { staleTime: Infinity } },
  })
  client.setQueryData(['infra', 'permissions'], {
    permissions,
    is_system_admin: false,
  })
  return render(
    <QueryClientProvider client={client}>
      <Detail node={input} />
    </QueryClientProvider>
  )
}

it('distinguishes missing data, zero, stale data and a revoked installation', () => {
  expect(metric(null, '%')).toBe('Unavailable')
  expect(metric(0, '%')).toBe('0%')
  expect(state({ ...node, online: null })).toBe('Unknown')
  expect(state({ ...node, stale: true })).toBe('Stale')
  expect(state({ ...node, revoked_at: '2026-01-01' })).toBe('Revoked')
})

it('hides log and control actions from a viewer', async () => {
  const screen = await detail(node, ['infra.nodes.view'])
  await screen.getByRole('tab', { name: 'Services' }).click()
  expect(screen.getByRole('tab', { name: 'Logs' }).elements()).toHaveLength(0)
  expect(
    screen.getByRole('button', { name: 'Restart SSH' }).elements()
  ).toHaveLength(0)
})

it('keeps offline data readable while blocking live operations', async () => {
  const screen = await detail({ ...node, online: false }, [
    'infra.nodes.logs',
    'infra.nodes.control',
  ])
  await screen.getByRole('tab', { name: 'Services' }).click()
  await expect
    .element(screen.getByRole('button', { name: 'Restart SSH' }))
    .toBeDisabled()
  expect(screen.getByRole('tab', { name: 'Logs' }).elements()).toHaveLength(0)
  await expect
    .element(screen.getByText(/Offline · Live actions unavailable/))
    .toBeVisible()
})

it('shows stale telemetry as Offline and preserves live operation guards', async () => {
  const screen = await detail({ ...node, stale: true }, [
    'infra.nodes.logs',
    'infra.nodes.control',
  ])
  await expect.element(screen.getByText(/Offline · Live actions unavailable — Telemetry is out of date/)).toBeVisible()
  await screen.getByRole('tab', { name: 'Services' }).click()
  await expect.element(screen.getByRole('button', { name: 'Restart SSH' })).toBeDisabled()
  expect(screen.getByRole('tab', { name: 'Logs' }).elements()).toHaveLength(0)
})

it('shows only the actions for the active node detail tab', async () => {
  const screen = await detail(node, [
    'infra.nodes.logs',
    'infra.nodes.control',
  ])
  for (const name of ['Overview', 'Health', 'Network']) {
    await screen.getByRole('tab', { name }).click()
    expect(screen.getByRole('button', { name: 'Restart SSH' }).elements()).toHaveLength(0)
    expect(screen.getByRole('button', { name: 'Read logs' }).elements()).toHaveLength(0)
    expect(screen.getByRole('combobox', { name: 'Service' }).elements()).toHaveLength(0)
  }

  await screen.getByRole('tab', { name: 'Services' }).click()
  await expect.element(screen.getByRole('button', { name: 'Restart SSH' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Read logs' }).elements()).toHaveLength(0)
  expect(screen.getByRole('combobox', { name: 'Service' }).elements()).toHaveLength(0)

  await screen.getByRole('tab', { name: 'Logs' }).click()
  const actions = screen.getByRole('group', { name: 'Log actions' })
  await expect.element(actions.getByRole('combobox', { name: 'Service' })).toBeVisible()
  await expect.element(actions.getByRole('button', { name: 'Read logs' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Restart SSH' }).elements()).toHaveLength(0)

  await screen.getByRole('tab', { name: 'Overview' }).click()
  expect(screen.getByRole('button', { name: 'Read logs' }).elements()).toHaveLength(0)
  expect(screen.getByRole('combobox', { name: 'Service' }).elements()).toHaveLength(0)
})

it('uses the shared Select to choose a log source', async () => {
  const screen = await detail(node, ['infra.nodes.logs'])
  await screen.getByRole('tab', { name: 'Logs' }).click()
  const source = screen.getByRole('combobox', { name: 'Service' })
  await expect.element(source).toHaveTextContent('Device Agent')
  await source.click()
  await page.getByRole('option', { name: 'SSH Server', exact: true }).click()
  await expect.element(source).toHaveTextContent('SSH Server')
  await expect.element(screen.getByRole('button', { name: 'Read logs' })).toBeEnabled()
})
