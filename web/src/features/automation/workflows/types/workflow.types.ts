export type AutomationWorkflow = {
  name: string
  version: string
  status: string
  updated_at: string
}

export type AutomationWorkflowListResponse = {
  items: AutomationWorkflow[]
}
