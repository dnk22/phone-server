import { type AutomationDevice } from './device.types'
import {
  type DeviceStreamController,
  type DeviceRealtimeControls,
  type NavigationAction,
  type StreamClientSnapshot,
  type TouchAction,
} from './stream.types'

export type DeviceCardProps = {
  device: AutomationDevice
  expanded: boolean
  onExpandedChange: (expanded: boolean) => void
}

export type DeviceCardHeaderProps = {
  device: AutomationDevice
  streamCapable: boolean
  onExpand: () => void
}

export type DeviceInformationProps = {
  device: AutomationDevice
}

export type DeviceControlsProps = {
  deviceId: string
  deviceName: string
  canControl: boolean
  canRestartStream?: boolean
  className?: string
  disabledReason?: string
  onNavigate: (action: NavigationAction) => void
  onRestartStream: () => void
}

export type DeviceExpandedDialogProps = {
  canvasId: string
  device: AutomationDevice
  open: boolean
  stream: DeviceStreamController
  onClose: () => void
}

export type DeviceFocusDialogProps = {
  device: AutomationDevice | null
  onClose: () => void
}

export type DeviceTabsProps = {
  device: AutomationDevice
  className?: string
}

export type MobileDeviceListProps = {
  devices: AutomationDevice[]
  onSelect: (device: AutomationDevice) => void
}

export type StreamStatusBadgeProps = {
  streamState: string
}

export type StreamSurfaceProps = {
  canvasId: string
  snapshot: StreamClientSnapshot
  canControl: boolean
  controlMode: boolean
  realtimeControls: DeviceRealtimeControls
  className?: string
  onRetry: () => void
  onCanvasReady: (canvasId: string, canvas: HTMLCanvasElement | null) => void
  onTouch: (
    action: TouchAction,
    pointerId: number,
    x: number,
    y: number
  ) => void
  onScroll: (x: number, y: number, deltaX: number, deltaY: number) => void
}

export type StreamSurfaceStateProps = Pick<
  StreamSurfaceProps,
  'snapshot' | 'canControl' | 'controlMode' | 'onRetry'
>

export type MobileDeviceDetailsProps = {
  device: AutomationDevice
  stream: DeviceStreamController
  onClose: () => void
}

export type ViewOnlyNoticeProps = {
  visible: boolean
}
