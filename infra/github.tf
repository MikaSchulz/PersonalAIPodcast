# GitHub brings new versions after a merge. It proves who it is with a token of its own, so no key is stored.
# It has no right to read files or messages. But it replaces the program that does, so whoever can change main
# could reach them. That is why main has to be protected.

resource "google_iam_workload_identity_pool" "github" {
  count = local.billed

  workload_identity_pool_id = "github"

  depends_on = [google_project_service.needed]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  count = local.billed

  workload_identity_pool_id          = google_iam_workload_identity_pool.github[0].workload_identity_pool_id
  workload_identity_pool_provider_id = "deploy"

  attribute_mapping = {
    "google.subject"          = "assertion.sub"
    "attribute.repository_id" = "assertion.repository_id"
  }

  # Anyone can open a pull request in a public repository. Only this one workflow on main gets in.
  attribute_condition = join(" && ", [
    "assertion.repository_id == \"${var.github_repository_id}\"",
    "assertion.ref == \"refs/heads/main\"",
    "assertion.workflow_ref.endsWith(\"/.github/workflows/deploy.yml@refs/heads/main\")",
  ])

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account" "deploy" {
  count = local.billed

  account_id   = "podcast-deploy"
  display_name = "Brings new versions from GitHub"

  depends_on = [google_project_service.needed]
}

resource "google_service_account_iam_member" "github_is_deploy" {
  count = local.billed

  service_account_id = google_service_account.deploy[0].name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github[0].name}/attribute.repository_id/${var.github_repository_id}"
}

resource "google_artifact_registry_repository_iam_member" "deploy_images" {
  count = local.billed

  repository = google_artifact_registry_repository.images[0].name
  location   = var.region
  role       = "roles/artifactregistry.writer"
  member     = google_service_account.deploy[0].member
}

# For the whole project, because waiting for a run needs rights that cannot be given for one job
resource "google_project_iam_member" "deploy_job" {
  count = local.billed

  project = var.project_id
  role    = "roles/run.developer"
  member  = google_service_account.deploy[0].member
}

resource "google_service_account_iam_member" "deploy_as_job" {
  count = local.billed

  service_account_id = google_service_account.job[0].name
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.deploy[0].member
}
