import { useDeviceStream } from '../hooks/use-device-stream'
import { type AutomationDevice } from '../types/device.types'
import { DeviceExpandedDialog } from './device-expanded-dialog'

type DeviceFocusDialogProps = {
  device: AutomationDevice | null
  onClose: () => void
}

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
