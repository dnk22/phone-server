import { useCallback, useEffect, useRef, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { getApiErrorMessage } from '@/services/api/api-error'
import { toast } from 'sonner'
import { automationDeviceApi } from '../api/device-api'
import { type DeviceScreenshotPreview } from '../types/device-action.types'

export function useDeviceActions(deviceId: string, deviceName: string) {
  const [preview, setPreview] = useState<DeviceScreenshotPreview | null>(null)
  const objectUrlRef = useRef<string | null>(null)

  const revokeObjectUrl = useCallback(() => {
    if (objectUrlRef.current) URL.revokeObjectURL(objectUrlRef.current)
    objectUrlRef.current = null
  }, [])

  useEffect(() => revokeObjectUrl, [revokeObjectUrl])

  const restartMutation = useMutation({
    mutationFn: () => automationDeviceApi.restart(deviceId),
    onSuccess: () => toast.success('Restart command sent'),
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })

  const screenshotMutation = useMutation({
    mutationFn: () => automationDeviceApi.screenshot(deviceId, deviceName),
    onSuccess: ({ blob, filename }) => {
      revokeObjectUrl()
      const url = URL.createObjectURL(blob)
      objectUrlRef.current = url
      setPreview({ blob, filename, url })
    },
    onError: (error) => toast.error(getApiErrorMessage(error)),
  })

  const closePreview = useCallback(() => {
    setPreview(null)
    revokeObjectUrl()
  }, [revokeObjectUrl])

  const downloadPreview = useCallback(() => {
    if (!preview) return
    const anchor = document.createElement('a')
    anchor.href = preview.url
    anchor.download = preview.filename
    anchor.click()
  }, [preview])

  return {
    preview,
    closePreview,
    downloadPreview,
    restartDevice: () => restartMutation.mutate(),
    captureScreenshot: () => screenshotMutation.mutate(),
    isRestartingDevice: restartMutation.isPending,
    isCapturingScreenshot: screenshotMutation.isPending,
  }
}
