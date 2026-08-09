const DEFAULT_LOCAL_API_BASE_URL = 'http://localhost:8000/api/v1'

function resolveApiBaseUrl() {
  const configuredUrl = import.meta.env.VITE_API_BASE_URL?.trim()

  if (!configuredUrl) {
    return DEFAULT_LOCAL_API_BASE_URL
  }

  if (import.meta.env.DEV) {
    try {
      const url = new URL(configuredUrl, window.location.origin)
      const isViteDevServer =
        url.hostname === window.location.hostname && url.port === '5173'

      if (isViteDevServer) {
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
  n8nEditorUrl: import.meta.env.VITE_N8N_EDITOR_URL?.trim() || null,
  comfyuiEditorUrl: import.meta.env.VITE_COMFYUI_EDITOR_URL?.trim() || null,
} as const
