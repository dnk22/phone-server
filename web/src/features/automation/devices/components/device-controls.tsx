import { useState } from 'react'
import { Ellipsis, LoaderCircle } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ConfirmDialog } from '@/components/confirm-dialog'
import {
  DEVICE_CONTROL_ACTIONS,
  NAVIGATION_ACTIONS,
} from '../constants/device-controls.constants'
import { useDeviceActions } from '../hooks/use-device-actions'
import { type DeviceControlsProps } from '../types/device-component.types'
import { ScreenshotPreviewDialog } from './screenshot-preview-dialog'

export function DeviceControls({
  deviceId,
  deviceName,
  canControl,
  canRestartStream = true,
  className,
  disabledReason = 'Control permission required',
  onNavigate,
  onRestartStream,
}: DeviceControlsProps) {
  const [restartDialogOpen, setRestartDialogOpen] = useState(false)
  const {
    preview,
    closePreview,
    downloadPreview,
    restartDevice,
    captureScreenshot,
    isRestartingDevice,
    isCapturingScreenshot,
  } = useDeviceActions(deviceId, deviceName)
  const RestartStreamIcon = DEVICE_CONTROL_ACTIONS.restartStream.icon
  const ScreenshotIcon = DEVICE_CONTROL_ACTIONS.screenshot.icon
  const RestartDeviceIcon = DEVICE_CONTROL_ACTIONS.restartDevice.icon

  const handleRestartDevice = () => {
    restartDevice()
    setRestartDialogOpen(false)
  }

  return (
    <>
      <div className={cn('grid grid-cols-4 border-t', className)}>
        {NAVIGATION_ACTIONS.map(({ action, label, icon: Icon }) => (
          <Button
            key={action}
            type='button'
            variant='ghost'
            className='h-11 rounded-none'
            disabled={!canControl}
            title={canControl ? label : disabledReason}
            onClick={() => onNavigate(action)}
          >
            <Icon />
            <span className='sr-only'>{label}</span>
          </Button>
        ))}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button type='button' variant='ghost' className='h-11 rounded-none'>
              <Ellipsis />
              <span className='sr-only'>More</span>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align='end'>
            <DropdownMenuItem
              disabled={isCapturingScreenshot}
              onSelect={captureScreenshot}
            >
              {isCapturingScreenshot ? (
                <LoaderCircle className='animate-spin' />
              ) : (
                <ScreenshotIcon />
              )}
              {DEVICE_CONTROL_ACTIONS.screenshot.label}
            </DropdownMenuItem>
            <DropdownMenuItem
              disabled={!canControl || !canRestartStream}
              onSelect={onRestartStream}
            >
              <RestartStreamIcon />
              {DEVICE_CONTROL_ACTIONS.restartStream.label}
            </DropdownMenuItem>
            <DropdownMenuItem
              disabled={!canControl || isRestartingDevice}
              variant='destructive'
              onSelect={() => setRestartDialogOpen(true)}
            >
              {isRestartingDevice ? (
                <LoaderCircle className='animate-spin' />
              ) : (
                <RestartDeviceIcon />
              )}
              {DEVICE_CONTROL_ACTIONS.restartDevice.label}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <ConfirmDialog
        open={restartDialogOpen}
        onOpenChange={setRestartDialogOpen}
        title='Restart device?'
        desc={`This will restart ${deviceName}. The device will be temporarily unavailable.`}
        confirmText='Restart device'
        destructive
        isLoading={isRestartingDevice}
        handleConfirm={handleRestartDevice}
      />
      <ScreenshotPreviewDialog
        preview={preview}
        onClose={closePreview}
        onDownload={downloadPreview}
      />
    </>
  )
}
