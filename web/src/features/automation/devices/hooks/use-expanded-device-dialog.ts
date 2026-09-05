import { useCallback, useState } from 'react'
import { useIsMobile } from '@/hooks/use-mobile'

export function useExpandedDeviceDialog(onClose: () => void) {
  const isMobile = useIsMobile()
  const [detailsOpen, setDetailsOpen] = useState(false)

  const closeDetails = useCallback(() => setDetailsOpen(false), [])
  const toggleDetails = useCallback(
    () => setDetailsOpen((current) => !current),
    []
  )
  const handleOpenChange = useCallback(
    (nextOpen: boolean) => {
      if (nextOpen) return
      setDetailsOpen(false)
      onClose()
    },
    [onClose]
  )

  return {
    isMobile,
    detailsOpen,
    closeDetails,
    toggleDetails,
    handleOpenChange,
  }
}
