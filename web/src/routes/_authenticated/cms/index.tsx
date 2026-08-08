import { createFileRoute, redirect } from '@tanstack/react-router'
import {
  getFirstAvailableNavigationTarget,
  navigationMenusQueryOptions,
} from '@/app/navigation'
import { NoAvailableModules } from '@/features/navigation/no-available-modules'

export const Route = createFileRoute('/_authenticated/cms/')({
  beforeLoad: async ({ context }) => {
    const navigation = await context.queryClient.ensureQueryData(
      navigationMenusQueryOptions()
    )
    const target = getFirstAvailableNavigationTarget(navigation)
    if (target) throw redirect({ to: target })
  },
  component: NoAvailableModules,
})
