# What an episode needs: a private bucket, the job, its identity and a place for its messages.

# Orders, profile, scripts, later audio. Never public: docs/decisions/0006
resource "google_storage_bucket" "episodes" {
  count = local.billed

  name                        = "${var.project_id}-episodes"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  # Deleted or overwritten files can be brought back for a week
  soft_delete_policy {
    retention_duration_seconds = 7 * 24 * 60 * 60
  }

  depends_on = [google_project_service.needed]

  lifecycle {
    prevent_destroy = true
  }
}

resource "google_service_account" "job" {
  count = local.billed

  account_id   = "podcast-job"
  display_name = "Makes episodes"

  depends_on = [google_project_service.needed]
}

resource "google_storage_bucket_iam_member" "job_files" {
  count = local.billed

  bucket = google_storage_bucket.episodes[0].name
  role   = "roles/storage.objectUser"
  member = google_service_account.job[0].member
}

# The writing guide. The job only reads it
resource "google_project_iam_member" "job_reads_database" {
  count = local.billed

  project = var.project_id
  role    = "roles/datastore.viewer"
  member  = google_service_account.job[0].member
}

resource "google_artifact_registry_repository" "images" {
  count = local.billed

  repository_id = "podcast"
  location      = var.region
  format        = "DOCKER"

  # 0.5 GB are free, an image takes about 75 MB. A failed deployment goes back to an earlier image, so several stay
  cleanup_policies {
    id     = "keep-the-last-five"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }
  cleanup_policies {
    id     = "delete-the-rest"
    action = "DELETE"
    condition {
      older_than = "86400s"
    }
  }

  depends_on = [google_project_service.needed]
}

resource "google_cloud_run_v2_job" "podcast" {
  count = local.billed

  name                = "podcast"
  location            = var.region
  deletion_protection = false # nothing is stored in it

  template {
    template {
      service_account = google_service_account.job[0].email
      timeout         = "3600s"
      max_retries     = 0 # a call that broke off may have been paid: docs/decisions/0022

      containers {
        # Google's example until the first deployment replaces it
        image = "us-docker.pkg.dev/cloudrun/container/job:latest"

        resources {
          limits = { cpu = "1", memory = "512Mi" }
        }

        dynamic "env" {
          for_each = local.settings
          content {
            name  = env.key
            value = env.value
          }
        }
      }
    }
  }

  depends_on = [google_storage_bucket_iam_member.job_files, google_project_iam_member.job_reads_database]

  lifecycle {
    ignore_changes = [client, client_version, template[0].template[0].containers[0].image]
  }
}

locals {
  settings = merge(
    {
      PODCAST_STORAGE      = "gs://${var.project_id}-episodes"
      GOOGLE_CLOUD_PROJECT = var.project_id
    },
    var.claude == null ? {} : { for name, value in {
      ANTHROPIC_FEDERATION_RULE_ID = var.claude.federation_rule_id
      ANTHROPIC_ORGANIZATION_ID    = var.claude.organization_id
      ANTHROPIC_SERVICE_ACCOUNT_ID = var.claude.service_account_id
      ANTHROPIC_WORKSPACE_ID       = var.claude.workspace_id
    } : name => value if value != null },
  )
}

# The job prints orders and plans, which can say something about the listener. Google's own place for messages
# is not bound to the EU, so they go to one in our region instead and are gone after two weeks.
resource "google_logging_project_bucket_config" "messages" {
  count = local.billed

  project        = var.project_id
  location       = var.region
  bucket_id      = "podcast"
  retention_days = 14

  depends_on = [google_project_service.needed]
}

locals {
  from_the_job = "resource.type=\"cloud_run_job\" AND logName:\"run.googleapis.com\""
}

resource "google_logging_project_sink" "messages" {
  count = local.billed

  name                   = "podcast"
  destination            = "logging.googleapis.com/${google_logging_project_bucket_config.messages[0].id}"
  filter                 = local.from_the_job
  unique_writer_identity = true
}

resource "google_logging_project_exclusion" "messages" {
  count = local.billed

  name        = "podcast"
  description = "Kept in ${var.region} instead"
  filter      = local.from_the_job

  depends_on = [google_logging_project_sink.messages]
}

# Mails to the owner of the billing account. A budget only warns. What really stops Cloud Run is a spend cap,
# which Terraform cannot set yet: see README.md
resource "google_billing_budget" "warning" {
  count = local.billed

  billing_account = var.billing_account
  display_name    = "${var.project_id}, everything"

  budget_filter {
    projects = ["projects/${google_project.app.number}"]
  }

  amount {
    specified_amount {
      units = tostring(var.warn_at)
    }
  }

  dynamic "threshold_rules" {
    for_each = [0.1, 0.5, 1]
    content {
      threshold_percent = threshold_rules.value
    }
  }

  depends_on = [google_project_service.needed]
}
