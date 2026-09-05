const CONTENT_DISPOSITION_FILENAME = /filename="?([^";]+)"?/i

export function screenshotFilename(
  contentDisposition: string | undefined,
  deviceName: string
) {
  const headerFilename = contentDisposition?.match(
    CONTENT_DISPOSITION_FILENAME
  )?.[1]
  if (headerFilename) return sanitizeFilename(headerFilename)

  const safeDeviceName = deviceName
    .replace(/[^a-zA-Z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .toLowerCase()
  return `${safeDeviceName || 'device'}-screenshot.png`
}

function sanitizeFilename(value: string) {
  const filename = value.split(/[\\/]/).pop()?.trim()
  return filename && filename.toLowerCase().endsWith('.png')
    ? filename
    : 'device-screenshot.png'
}
