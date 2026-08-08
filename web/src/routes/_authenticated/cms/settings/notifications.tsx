import { createFileRoute } from '@tanstack/react-router'
import { SettingsNotifications } from '@/features/settings/notifications'

export const Route = createFileRoute(
  '/_authenticated/cms/settings/notifications'
)({
  component: SettingsNotifications,
})
