import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { apiClient } from '@/services/api/api-client'
import { expect, it, vi } from 'vitest'
import { render } from 'vitest-browser-react'
import { Deployment } from './deployment'

const phone = {
  device_id: 'device-' + '1'.repeat(20),
  name: 'Test',
  snapshot: null,
  last_seen: null,
  stale: false,
  online: true,
  revoked_at: null,
  usb_seen: '2026-12-14T00:00:00Z',
}

it('reopens an existing gate and only posts the observed revision on Continue', async () => {
  const get = vi.spyOn(apiClient, 'get').mockResolvedValue({
    data: {
      id: 'job',
      state: 'waiting_for_user',
      active: true,
      step: 1,
      version: 7,
      operation: 'install',
      groups: ['completed', 'waiting_for_user', 'pending', 'pending'],
      logs: [
        {
          at: phone.usb_seen,
          level: 'warning',
          step: 1,
          message: 'Launch Boot',
        },
      ],
    },
  })
  const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: {} })
  const cache = new QueryClient()
  try {
    const screen = await render(
      <QueryClientProvider client={cache}>
        <Deployment node={phone} admin={false} />
      </QueryClientProvider>
    )
    const trigger = screen.getByRole('button', { name: 'View deployment' })
    await trigger.click()
    await expect
      .element(screen.getByRole('status'))
      .toHaveTextContent('Launch Boot')
    await screen.getByRole('button', { name: 'Close' }).first().click()
    expect(post).not.toHaveBeenCalled()
    await trigger.click()
    await screen.getByRole('button', { name: 'Continue' }).click()
    await vi.waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/infrastructure/nodes/' + phone.device_id + '/deployment/job',
        { action: 'continue', step: 1, version: 7 }
      )
    )
  } finally {
    get.mockRestore()
    post.mockRestore()
    cache.clear()
  }
})
