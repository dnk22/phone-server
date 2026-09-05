export const API_ENDPOINTS = {
  admin: {
    features: '/admin/features',
    feature: (featureCode: string) => `/admin/features/${featureCode}`,
    featurePermissions: (featureCode: string) =>
      `/admin/features/${featureCode}/permissions`,
    permissionResolve: '/admin/permissions/resolve',
    menuGroups: '/admin/menu-groups',
    menuGroup: (groupCode: string) => `/admin/menu-groups/${groupCode}`,
    menus: '/admin/menus',
    menu: (menuId: string) => `/admin/menus/${menuId}`,
    plans: '/admin/plans',
    plan: (planId: string) => `/admin/plans/${planId}`,
    planPermissions: (planId: string) => `/admin/plans/${planId}/permissions`,
    products: '/admin/products',
    product: (productId: string) => `/admin/products/${productId}`,
    subscriptions: '/admin/subscriptions',
    userSubscriptions: (userId: string) =>
      `/admin/subscriptions/users/${userId}`,
    cancelSubscription: (subscriptionId: string) =>
      `/admin/subscriptions/${subscriptionId}/cancel`,
    suspendSubscription: (subscriptionId: string) =>
      `/admin/subscriptions/${subscriptionId}/suspend`,
    resumeSubscription: (subscriptionId: string) =>
      `/admin/subscriptions/${subscriptionId}/resume`,
    users: '/admin/users',
    user: (userId: string) => `/admin/users/${userId}`,
    activateUser: (userId: string) => `/admin/users/${userId}/activate`,
    deactivateUser: (userId: string) => `/admin/users/${userId}/deactivate`,
  },
  auth: {
    forgotPassword: '/auth/forgot-password',
    login: '/auth/login',
    logout: '/auth/logout',
    me: '/auth/me',
    refresh: '/auth/refresh',
    register: '/auth/register',
  },
  automation: {
    devices: '/automation/devices',
    device: (deviceId: string) => `/automation/devices/${deviceId}`,
    restartDevice: (deviceId: string) =>
      `/automation/devices/${deviceId}/restart`,
    screenshotDevice: (deviceId: string) =>
      `/automation/devices/${deviceId}/screenshot`,
    deviceStreams: (deviceId: string) =>
      `/automation/devices/${deviceId}/streams`,
    deviceStream: (deviceId: string, sessionId: string) =>
      `/automation/devices/${deviceId}/streams/${sessionId}`,
    workflows: '/automation/workflows',
  },
  multimedia: {
    videoDownloads: '/multimedia/video-downloads',
    inspectVideoDownload: '/multimedia/video-downloads/inspect',
    videoDownloadJob: (jobId: string) => `/multimedia/video-downloads/${jobId}`,
    cancelVideoDownloadJob: (jobId: string) =>
      `/multimedia/video-downloads/${jobId}/cancel`,
    workflows: '/multimedia/workflows',
  },
  navigation: {
    menus: '/navigation/menus',
  },
} as const

export const AUTH_REFRESH_EXCLUDED_ENDPOINTS = new Set<string>([
  API_ENDPOINTS.auth.forgotPassword,
  API_ENDPOINTS.auth.login,
  API_ENDPOINTS.auth.logout,
  API_ENDPOINTS.auth.refresh,
  API_ENDPOINTS.auth.register,
])
