export const permissionQueryKeys = {
  all: ['admin-permissions'] as const,
  resolves: () => [...permissionQueryKeys.all, 'resolve'] as const,
  resolveByProduct: (productCode: string) =>
    [...permissionQueryKeys.resolves(), productCode] as const,
}
