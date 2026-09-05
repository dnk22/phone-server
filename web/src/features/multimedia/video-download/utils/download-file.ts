import { resolveBrowserUrl } from '@/config/env'

export function downloadFile(url: string): void {
  const anchor = document.createElement('a')
  anchor.href = resolveBrowserUrl(url)
  anchor.rel = 'noopener noreferrer'
  anchor.style.display = 'none'
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
}
