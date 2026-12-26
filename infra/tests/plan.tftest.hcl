# Plans against a stand-in for Google, so no sign-in is needed: terraform test
mock_provider "google" {}
mock_provider "google" {
  alias = "account"
}

variables {
  project_id           = "example-project"
  github_repository_id = "123"
}

run "without_a_billing_account_only_the_free_part_exists" {
  command = plan

  assert {
    condition     = google_project.app.billing_account == null && length(google_project_service.needed) == 2
    error_message = "Nothing that costs money may exist without a billing account."
  }
  assert {
    condition = alltrue([for resources in [
      google_storage_bucket.episodes, google_cloud_run_v2_job.podcast, google_artifact_registry_repository.images,
      google_billing_budget.warning, google_service_account.deploy,
    ] : length(resources) == 0])
    error_message = "Nothing that costs money may exist without a billing account."
  }
}

run "with_a_billing_account" {
  command = plan

  variables {
    billing_account = "012345-6789AB-CDEF01"
  }

  assert {
    condition     = google_storage_bucket.episodes[0].public_access_prevention == "enforced" && google_storage_bucket.episodes[0].uniform_bucket_level_access
    error_message = "The bucket must never be public."
  }
  assert {
    condition = alltrue([for place in [
      google_storage_bucket.episodes[0].location, google_cloud_run_v2_job.podcast[0].location,
      google_firestore_database.main.location_id, google_logging_project_bucket_config.messages[0].location,
      google_artifact_registry_repository.images[0].location,
    ] : place == "europe-west1"])
    error_message = "Everything stays in Belgium."
  }
  assert {
    condition     = google_cloud_run_v2_job.podcast[0].template[0].template[0].max_retries == 0
    error_message = "A run that repeats itself could pay twice."
  }
  assert {
    condition     = strcontains(google_iam_workload_identity_pool_provider.github[0].attribute_condition, "repository_id == \"123\"") && strcontains(google_iam_workload_identity_pool_provider.github[0].attribute_condition, "deploy.yml@refs/heads/main")
    error_message = "Only our own deployment on main may sign in."
  }
  assert {
    condition     = !contains([for setting in google_cloud_run_v2_job.podcast[0].template[0].template[0].containers[0].env : setting.name], "ANTHROPIC_FEDERATION_RULE_ID")
    error_message = "Without IDs from the Claude Console, the program must not try to use them."
  }
}

run "with_claude" {
  command = plan

  variables {
    billing_account = "012345-6789AB-CDEF01"
    claude = {
      federation_rule_id = "fdrl_x"
      organization_id    = "org"
      service_account_id = "svac_x"
    }
  }

  assert {
    condition     = length(google_cloud_run_v2_job.podcast[0].template[0].template[0].containers[0].env) == 5
    error_message = "The job needs the IDs that exist, and no empty ones."
  }
}
