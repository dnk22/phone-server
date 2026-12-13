import { expect, it, vi } from 'vitest'
import { render } from 'vitest-browser-react'
import { userEvent } from 'vitest/browser'
import { type Node } from '../nodes'
import { NodeList } from './node-list'

const online: Node = {
  device_id: 'device-' + 'a'.repeat(20),
  name: 'Online device',
  online: true,
  stale: false,
  revoked_at: null,
  snapshot: null,
  last_seen: null,
}
const offline: Node = {
  ...online,
  device_id: 'device-' + 'b'.repeat(20),
  name: 'Offline device',
  online: false,
}

it('filters by node status from a dashboard deep link', async () => {
  const screen = await render(
    <NodeList nodes={[online, offline]} selection={{ status: 'Offline' }} onSelectionChange={vi.fn()} />
  )
  await expect.element(screen.getByText('1 of 2 nodes')).toBeVisible()
  await expect.element(screen.getByRole('button', { name: /Offline device/ })).toBeVisible()
  expect(screen.getByRole('button', { name: /Online device/ }).elements()).toHaveLength(0)
})

it('searches names and IDs and opens the matching node', async () => {
  const onSelectionChange = vi.fn()
  const screen = await render(
    <NodeList nodes={[online, offline]} selection={{}} onSelectionChange={onSelectionChange} />
  )
  await userEvent.fill(screen.getByRole('textbox', { name: 'Search nodes' }), offline.device_id)
  await expect.element(screen.getByText('1 of 2 nodes')).toBeVisible()
  await screen.getByRole('button', { name: /Offline device/ }).click()
  expect(onSelectionChange).toHaveBeenCalledWith({ node: offline.device_id })
})

it('shows unavailable telemetry without zero-valued meters and handles empty search', async () => {
  const screen = await render(
    <NodeList nodes={[online]} selection={{}} onSelectionChange={vi.fn()} />
  )
  expect(screen.getByRole('progressbar').elements()).toHaveLength(0)
  await userEvent.fill(screen.getByRole('textbox', { name: 'Search nodes' }), 'no match')
  await expect.element(screen.getByText('No matching nodes')).toBeVisible()
})
