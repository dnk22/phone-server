import { type MobileDeviceDetailsProps } from '../../types/device-component.types'
import { DeviceTabs } from '../device-tabs'
import { ViewOnlyNotice } from './view-only-notice'

export function MobileDeviceDetails({
  device,
  stream,
  onClose,
}: MobileDeviceDetailsProps) {
  return (
    <>
      <button
        type='button'
        className='absolute inset-0 z-20 cursor-default bg-black/55'
        aria-label='Close device details'
        onClick={onClose}
      />
      <div
        id='expanded-device-details'
        role='dialog'
        aria-label='Device details'
        aria-modal='true'
        className='absolute inset-x-0 bottom-0 z-30 flex h-[min(70dvh,36rem)] min-h-0 animate-in flex-col overflow-hidden border-t bg-background shadow-2xl duration-200 slide-in-from-bottom'
      >
        <ViewOnlyNotice
          visible={!stream.canControl && Boolean(stream.session)}
        />
        <DeviceTabs device={device} className='min-h-0 flex-1' />
      </div>
    </>
  )
}
