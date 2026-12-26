output "github_variables" {
  description = "Variables for the GitHub repository. None is secret. Without them nothing is deployed."
  value = local.billed == 0 ? {} : {
    GCP_REGION   = var.region
    GCP_IMAGE    = "${var.region}-docker.pkg.dev/${var.project_id}/podcast/podcast"
    GCP_PROJECT  = var.project_id
    GCP_DEPLOYER = google_service_account.deploy[0].email
    GCP_PROVIDER = google_iam_workload_identity_pool_provider.github[0].name
  }
}

output "job_identity" {
  description = "Who the job is. The Claude Console asks for both to connect it."
  value = local.billed == 0 ? null : {
    email     = google_service_account.job[0].email
    unique_id = google_service_account.job[0].unique_id
  }
}
