import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render } from 'vitest-browser-react'
import { userEvent } from 'vitest/browser'
import { authApi } from '../../api/auth.api'
import { ForgotPasswordForm } from './forgot-password-form'

vi.mock('../../api/auth.api', () => ({
  authApi: { forgotPassword: vi.fn() },
}))

async function setup() {
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false } },
  })
  const screen = await render(
    <QueryClientProvider client={client}>
      <ForgotPasswordForm />
    </QueryClientProvider>
  )
  return {
    screen,
    email: screen.getByRole('textbox', { name: /^Email$/i }),
    submit: screen.getByRole('button', { name: /^Continue$/i }),
  }
}

describe('ForgotPasswordForm', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(authApi.forgotPassword).mockResolvedValue({
      message: 'Check your email.',
    })
  })

  it('renders email field and continue button', async () => {
    const { email, submit } = await setup()
    await expect.element(email).toBeInTheDocument()
    await expect.element(submit).toBeInTheDocument()
  })

  it('shows validation when submitting empty form', async () => {
    const { screen, submit } = await setup()
    await userEvent.click(submit)
    await expect
      .element(screen.getByText(/^Please enter your email\.$/i))
      .toBeInTheDocument()
    expect(authApi.forgotPassword).not.toHaveBeenCalled()
  })

  it('requests a password reset through the API and resets the form', async () => {
    const { email, submit } = await setup()
    await userEvent.fill(email, 'a@b.com')
    await userEvent.click(submit)
    await vi.waitFor(() =>
      expect(authApi.forgotPassword).toHaveBeenCalledExactlyOnceWith({
        email: 'a@b.com',
      })
    )
    await expect.element(email).toHaveValue('')
  })
})
