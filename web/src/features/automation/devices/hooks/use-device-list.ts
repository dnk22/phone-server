import { useCallback, useMemo, useState } from 'react'
import {
  DEVICE_DESKTOP_QUERY,
  EMPTY_DEVICES,
} from '../constants/device.constants'
import { useAutomationDevices } from './use-automation-devices'
import { useMediaQuery } from './use-media-query'

export function useDeviceList() {
  const devicesQuery = useAutomationDevices()
  const isDesktopLayout = useMediaQuery(DEVICE_DESKTOP_QUERY)
  const [search, setSearch] = useState('')
  const [focusedDeviceId, setFocusedDeviceId] = useState<string | null>(null)
  const devices = devicesQuery.data?.items ?? EMPTY_DEVICES

  const focusedDevice = focusedDeviceId
    ? (devices.find((device) => device.device_id === focusedDeviceId) ?? null)
    : null
  const filteredDevices = useMemo(() => {
    const normalizedSearch = search.trim().toLocaleLowerCase()
    return devices.filter(
      (device) =>
        !normalizedSearch ||
        device.name.toLocaleLowerCase().includes(normalizedSearch) ||
        device.model?.toLocaleLowerCase().includes(normalizedSearch)
    )
  }, [devices, search])

  const focusDevice = useCallback((deviceId: string | null) => {
    setFocusedDeviceId(deviceId)
  }, [])

  return {
    devicesQuery,
    devices,
    filteredDevices,
    focusedDevice,
    focusedDeviceId,
    isDesktopLayout,
    search,
    setSearch,
    focusDevice,
  }
}
