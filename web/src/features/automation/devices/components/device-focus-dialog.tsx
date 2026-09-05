import { useDeviceStream } from '../hooks/use-device-stream'
import { type DeviceFocusDialogProps } from '../types/device-component.types'
import { DeviceExpandedDialog } from './device-expanded-dialog'

export function DeviceFocusDialog({ device, onClose }: DeviceFocusDialogProps) {
  const stream = useDeviceStream({
    deviceId: device?.device_id ?? '',
    profile: 'focus',
    enabled: Boolean(device?.stream_available),
  })

  return device ? (
    <DeviceExpandedDialog
      canvasId='mobile-detail'
      device={device}
      open
      stream={stream}
      onClose={onClose}
    />
  ) : null
}
