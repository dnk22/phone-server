export { getNavigationIcon } from './icon-registry'
export {
  navigationMenusQueryOptions,
  navigationQueryKeys,
  useNavigationMenus,
} from './navigation.query'
export {
  getFirstAvailableNavigationTarget,
  getMenuRoute,
  getValidatedMenuRoute,
  isNavigationPathAvailable,
  menuRouteRegistry,
} from './route-registry'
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
export type { MenuRoute } from './route-registry'
