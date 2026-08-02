import { authApi } from './api/auth.api'
import { useAuthStore } from './store/auth.store'

let bootstrapPromise: Promise<void> | null = null

export function bootstrapAuth(): Promise<void> {
  bootstrapPromise ??= (async () => {
    const { setAuthenticated, setInitializing, setUnauthenticated } =
      useAuthStore.getState()

    setInitializing()

    try {
      const user = await authApi.getMe()
      setAuthenticated(user)
    } catch {
      setUnauthenticated()
    }
  })()

  return bootstrapPromise
}

export function resetAuthBootstrap() {
  bootstrapPromise = null
}
