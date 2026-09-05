export type DeviceScreenshot = {
  blob: Blob
  filename: string
}

export type DeviceScreenshotPreview = DeviceScreenshot & {
  url: string
}

export type ScreenshotPreviewDialogProps = {
  preview: DeviceScreenshotPreview | null
  onClose: () => void
  onDownload: () => void
}
