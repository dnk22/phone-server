export { getNavigationIcon } from './icon-registry'
export {
  navigationMenusQueryOptions,
  navigationQueryKeys,
  useNavigationMenus,
} from './navigation.query'
export {
  filterNavigationGroups,
  getFirstAvailableNavigationTarget,
  getValidatedMenuRoute,
  initializeNavigationRoutes,
  isNavigationPathAvailable,
} from './navigation-route-resolver'
export { resolvePostAuthTarget } from './post-auth-target'
export {
  requireAuthenticated,
  requireFeature,
  requireSystemAdmin,
} from './guards'
export type {
  NavigationMenuGroup,
  NavigationMenuItem,
  NavigationResponse,
} from './navigation.types'
export type { MenuRoute } from './navigation-route-resolver'
