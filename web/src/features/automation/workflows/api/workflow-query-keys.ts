export const automationWorkflowQueryKeys = {
  all: ['automation-workflows'] as const,
  list: () => [...automationWorkflowQueryKeys.all, 'list'] as const,
}
