const DEFAULT_LOCAL_API_BASE_URL = '/api/v1'

const LOOPBACK_HOSTNAMES = new Set(['localhost', '127.0.0.1', '[::1]'])

function isLoopbackHostname(hostname: string) {
  return LOOPBACK_HOSTNAMES.has(hostname)
}

export function resolveBrowserUrl(configuredUrl: string) {
  if (typeof window === 'undefined') return configuredUrl

  try {
    const url = new URL(configuredUrl, window.location.origin)
    if (
      isLoopbackHostname(url.hostname) &&
      !isLoopbackHostname(window.location.hostname)
    ) {
      url.hostname = window.location.hostname
    }
    return url.toString()
  } catch {
    return configuredUrl
  }
}

function resolveApiBaseUrl() {
  const configuredUrl = import.meta.env.VITE_API_BASE_URL?.trim()

  if (!configuredUrl) {
    return DEFAULT_LOCAL_API_BASE_URL
  }

  if (import.meta.env.DEV) {
    try {
      const url = new URL(configuredUrl, window.location.origin)
      const isViteDevServer = url.port === '5173'
      const isLocalCoreApi =
        isLoopbackHostname(url.hostname) && url.port === '8000'

      if (isViteDevServer || isLocalCoreApi) {
        return DEFAULT_LOCAL_API_BASE_URL
      }
    } catch {
      return DEFAULT_LOCAL_API_BASE_URL
    }
  }

  return configuredUrl
}

const apiBaseUrl = resolveApiBaseUrl()

if (!apiBaseUrl.trim()) {
  throw new Error('VITE_API_BASE_URL must not be empty.')
}

export const env = {
  apiBaseUrl,
  n8nEditorUrl: import.meta.env.VITE_N8N_EDITOR_URL?.trim()
    ? resolveBrowserUrl(import.meta.env.VITE_N8N_EDITOR_URL.trim())
    : null,
  comfyuiEditorUrl: import.meta.env.VITE_COMFYUI_EDITOR_URL?.trim()
    ? resolveBrowserUrl(import.meta.env.VITE_COMFYUI_EDITOR_URL.trim())
    : null,
} as const
