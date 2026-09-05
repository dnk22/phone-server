import { Info, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { useExpandedDeviceDialog } from '../../hooks/use-expanded-device-dialog'
import { type DeviceExpandedDialogProps } from '../../types/device-component.types'
import { DeviceControls } from '../device-controls'
import { DeviceTabs } from '../device-tabs'
import { StreamSurface } from '../stream-surface'
import { MobileDeviceDetails } from './mobile-device-details'
import { ViewOnlyNotice } from './view-only-notice'

export function DeviceExpandedDialog({
  canvasId,
  device,
  open,
  stream,
  onClose,
}: DeviceExpandedDialogProps) {
  const {
    isMobile,
    detailsOpen,
    closeDetails,
    toggleDetails,
    handleOpenChange,
  } = useExpandedDeviceDialog(onClose)

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent
        showCloseButton={false}
        className={cn(
          'flex h-dvh w-screen max-w-none flex-col gap-0 overflow-hidden rounded-none p-0 md:h-[min(90vh,900px)] md:w-[min(94vw,1200px)] md:max-w-none md:rounded-lg'
        )}
      >
        <DialogHeader className='min-h-14 shrink-0 flex-row items-center gap-3 border-b px-3 py-2 sm:px-5'>
          <div className='min-w-0 flex-1 text-left'>
            <DialogTitle className='truncate text-base'>
              {device.model ?? 'Unknown model'}
            </DialogTitle>
            <DialogDescription className='flex items-center gap-2 truncate text-xs text-muted-foreground'>
              {device.android_version
                ? `Android ${device.android_version}`
                : 'Android unknown'}
              <span className='size-1 rounded-full bg-muted-foreground/60' />
              <span className='shrink-0'>{device.connection_label}</span>
            </DialogDescription>
          </div>
          <Button
            type='button'
            size='icon'
            variant={detailsOpen ? 'secondary' : 'ghost'}
            className='md:hidden'
            aria-expanded={detailsOpen}
            aria-controls='expanded-device-details'
            title={detailsOpen ? 'Hide device details' : 'Show device details'}
            onClick={toggleDetails}
          >
            <Info />
            <span className='sr-only'>Device details</span>
          </Button>
          <Button
            type='button'
            size='icon'
            variant='ghost'
            title='Close expanded device'
            onClick={() => handleOpenChange(false)}
          >
            <X />
            <span className='sr-only'>Close expanded device</span>
          </Button>
        </DialogHeader>

        <div className='relative grid min-h-0 flex-1 overflow-hidden md:grid-cols-[minmax(280px,1fr)_minmax(280px,0.72fr)]'>
          <div className='flex min-h-0 flex-col bg-neutral-950'>
            <StreamSurface
              canvasId={canvasId}
              snapshot={stream.snapshot}
              canControl={stream.canControl}
              controlMode
              realtimeControls={stream.realtimeControls}
              className='min-h-0 flex-1'
              onRetry={() => void stream.retry()}
              onCanvasReady={stream.setCanvasElement}
              onTouch={stream.sendTouch}
              onScroll={stream.sendScroll}
            />
            <div className='bg-background'>
              <DeviceControls
                deviceId={device.device_id}
                deviceName={device.name}
                canControl={stream.canControl}
                canRestartStream={device.stream_available}
                onNavigate={stream.sendNavigation}
                onRestartStream={() => void stream.retry()}
              />
            </div>
          </div>

          {!isMobile ? (
            <div className='flex min-h-0 min-w-0 flex-col overflow-hidden'>
              <ViewOnlyNotice
                visible={!stream.canControl && Boolean(stream.session)}
              />
              <DeviceTabs device={device} className='min-h-0 flex-1' />
            </div>
          ) : null}

          {isMobile && detailsOpen ? (
            <MobileDeviceDetails
              device={device}
              stream={stream}
              onClose={closeDetails}
            />
          ) : null}
        </div>
      </DialogContent>
    </Dialog>
  )
}
