/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string
  readonly VITE_N8N_EDITOR_URL?: string
  readonly VITE_COMFYUI_EDITOR_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
