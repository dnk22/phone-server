import { createFileRoute } from '@tanstack/react-router'
import { requireFeature } from '@/app/navigation'
import { AutomationDeviceListPage } from '@/features/automation/devices'

export const Route = createFileRoute('/_authenticated/cms/automation/devices/')(
  {
    beforeLoad: ({ context, location }) =>
      requireFeature(context, 'auto.device', location.href),
    staticData: { menuCode: 'auto.device' },
    component: AutomationDeviceListPage,
  }
)
