import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render } from 'vitest-browser-react'
import { userEvent } from 'vitest/browser'
import { authApi } from '../../api/auth.api'
import { type RegisterResponse } from '../../api/auth.types'
import { useAuthStore } from '../../store/auth.store'
import { SignUpForm } from './sign-up-form'

const navigate = vi.hoisted(() => vi.fn())

vi.mock('../../api/auth.api', () => ({
  authApi: { register: vi.fn() },
}))
vi.mock('@/app/navigation/navigation.api', () => ({
  navigationApi: {
    getMenus: vi.fn(async () => ({ groups: [], feature_codes: [] })),
  },
}))
vi.mock('@tanstack/react-router', async (original) => ({
  ...(await original<typeof import('@tanstack/react-router')>()),
  useNavigate: () => navigate,
}))

async function setup() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  const screen = await render(
    <QueryClientProvider client={client}>
      <SignUpForm />
    </QueryClientProvider>
  )
  return {
    screen,
    email: screen.getByRole('textbox', { name: /^Email$/i }),
    password: screen.getByLabelText(/^Password$/i),
    confirm: screen.getByLabelText(/^Confirm Password$/i),
    submit: screen.getByRole('button', { name: /^Create Account$/i }),
  }
}

describe('SignUpForm', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useAuthStore.getState().setUnauthenticated()
  })

  it('renders fields and submit button', async () => {
    const { email, password, confirm, submit } = await setup()
    for (const field of [email, password, confirm, submit]) {
      await expect.element(field).toBeInTheDocument()
    }
  })

  it('shows validation messages when submitting empty form', async () => {
    const { screen, submit } = await setup()
    await userEvent.click(submit)
    await expect
      .element(screen.getByText('Please enter your email.'))
      .toBeInTheDocument()
    await expect
      .element(screen.getByText('Please enter your password.'))
      .toBeInTheDocument()
    await expect
      .element(screen.getByText('Please confirm your password.'))
      .toBeInTheDocument()
    expect(authApi.register).not.toHaveBeenCalled()
  })

  it('shows a mismatch error when passwords do not match', async () => {
    const { screen, email, password, confirm, submit } = await setup()
    await userEvent.fill(email, 'a@b.com')
    await userEvent.fill(password, '12345678')
    await userEvent.fill(confirm, '87654321')
    await userEvent.click(submit)
    await expect
      .element(screen.getByText("Passwords don't match."))
      .toBeInTheDocument()
    expect(authApi.register).not.toHaveBeenCalled()
  })

  it('disables submit while the API is pending and authenticates on success', async () => {
    let resolve!: (value: RegisterResponse) => void
    vi.mocked(authApi.register).mockImplementationOnce(
      () =>
        new Promise<RegisterResponse>((done) => {
          resolve = done
        })
    )
    const { email, password, confirm, submit } = await setup()
    await userEvent.fill(email, 'a@b.com')
    await userEvent.fill(password, '12345678')
    await userEvent.fill(confirm, '12345678')
    await userEvent.click(submit)
    await vi.waitFor(() =>
      expect(authApi.register).toHaveBeenCalledExactlyOnceWith({
        email: 'a@b.com',
        password: '12345678',
      })
    )
    await expect.element(submit).toBeDisabled()
    const user = {
      id: 'test-user',
      email: 'a@b.com',
      is_active: true,
      is_system_admin: false,
    }
    resolve({ user })
    await vi.waitFor(() =>
      expect(navigate).toHaveBeenCalledWith({ to: '/cms', replace: true })
    )
    await expect.element(submit).toBeEnabled()
    expect(useAuthStore.getState().user).toEqual(user)
  })
})
