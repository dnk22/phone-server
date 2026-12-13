import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render } from 'vitest-browser-react'
import { userEvent } from 'vitest/browser'
import { authApi } from '../../api/auth.api'
import { type AuthUser } from '../../api/auth.types'
import { useAuthStore } from '../../store/auth.store'
import { UserAuthForm } from './user-auth-form'

const navigate = vi.hoisted(() => vi.fn())

vi.mock('../../api/auth.api', () => ({
  authApi: { login: vi.fn() },
}))
vi.mock('@/app/navigation/navigation.api', () => ({
  navigationApi: {
    getMenus: vi.fn(async () => ({ groups: [], feature_codes: [] })),
  },
}))
vi.mock('@tanstack/react-router', async (original) => ({
  ...(await original<typeof import('@tanstack/react-router')>()),
  useNavigate: () => navigate,
  useRouter: () => ({ matchRoutes: (pathname: string) => [{ pathname }] }),
  Link: ({
    children,
    to,
    className,
  }: {
    children: React.ReactNode
    to: string
    className?: string
  }) => (
    <a href={to} className={className}>
      {children}
    </a>
  ),
}))

const user: AuthUser = {
  id: 'test-user',
  email: 'a@b.com',
  is_active: true,
  is_system_admin: false,
}

async function setup(redirectTo?: string) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  const screen = await render(
    <QueryClientProvider client={client}>
      <UserAuthForm redirectTo={redirectTo} />
    </QueryClientProvider>
  )
  return {
    screen,
    email: screen.getByRole('textbox', { name: /^Email$/i }),
    password: screen.getByLabelText(/^Password$/i),
    submit: screen.getByRole('button', { name: /^Sign in$/i }),
  }
}

describe('UserAuthForm', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useAuthStore.getState().setUnauthenticated()
    vi.mocked(authApi.login).mockResolvedValue({ user })
  })

  it('renders fields, submit button, and forgot password link', async () => {
    const { screen, email, password, submit } = await setup()
    await expect.element(email).toBeInTheDocument()
    await expect.element(password).toBeInTheDocument()
    await expect.element(submit).toBeInTheDocument()
    await expect
      .element(screen.getByText(/^Forgot password\?$/i))
      .toBeInTheDocument()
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
    expect(authApi.login).not.toHaveBeenCalled()
  })

  it('authenticates via the API and navigates to the default CMS route', async () => {
    const { email, password, submit } = await setup()
    await userEvent.fill(email, user.email)
    await userEvent.fill(password, '12345678')
    await userEvent.click(submit)
    await vi.waitFor(() =>
      expect(navigate).toHaveBeenCalledWith({ to: '/cms', replace: true })
    )
    expect(authApi.login).toHaveBeenCalledExactlyOnceWith({
      email: user.email,
      password: '12345678',
    })
    expect(useAuthStore.getState().user).toEqual(user)
    expect(useAuthStore.getState().status).toBe('authenticated')
  })

  it('navigates to a permitted redirectTo route when provided', async () => {
    const { email, password, submit } = await setup('/cms/settings')
    await userEvent.fill(email, user.email)
    await userEvent.fill(password, '12345678')
    await userEvent.click(submit)
    await vi.waitFor(() =>
      expect(navigate).toHaveBeenCalledWith({
        to: '/cms/settings',
        replace: true,
      })
    )
    expect(useAuthStore.getState().user).toEqual(user)
  })
})
