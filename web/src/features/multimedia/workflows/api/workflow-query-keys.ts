export const multimediaWorkflowQueryKeys = {
  all: ['multimedia-workflows'] as const,
  list: () => [...multimediaWorkflowQueryKeys.all, 'list'] as const,
}
