variable "project_id" {
  description = "ID of the Google Cloud project, unique in the world."
  type        = string
}

variable "region" {
  description = "Where everything runs and is stored. The database can never be moved."
  type        = string
  default     = "europe-west1"
}

variable "billing_account" {
  description = "ID of the billing account, such as 012345-6789AB-CDEF01. Empty: only the free database exists."
  type        = string
  default     = ""
}

variable "warn_at" {
  description = "Amount per month, in whole units of the billing account's currency, for the warning mails."
  type        = number
  default     = 1
}

variable "github_repository_id" {
  description = "Number of the GitHub repository that may deploy: gh api repos/OWNER/NAME --jq .id"
  type        = string
}

variable "claude" {
  description = "IDs from the Claude Console under Workload identity. Not secret. Null until they exist."
  type = object({
    federation_rule_id = string
    organization_id    = string
    service_account_id = string
    workspace_id       = optional(string)
  })
  default = null
}
