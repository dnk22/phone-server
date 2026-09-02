export const automationDeviceQueryKeys = {
  all: ['automation-devices'] as const,
  list: () => [...automationDeviceQueryKeys.all, 'list'] as const,
  detail: (deviceId: string) =>
    [...automationDeviceQueryKeys.all, 'detail', deviceId] as const,
}
