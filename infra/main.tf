# The project with its database. This part is free and needs no billing account.
locals {
  # Everything below that needs a billing account only exists with one
  billed = var.billing_account == "" ? 0 : 1

  services = toset(concat(
    ["firestore.googleapis.com", "firebaserules.googleapis.com"],
    local.billed == 0 ? [] : [
      "artifactregistry.googleapis.com",
      "billingbudgets.googleapis.com",
      "cloudresourcemanager.googleapis.com",
      "iam.googleapis.com",
      "iamcredentials.googleapis.com",
      "logging.googleapis.com",
      "run.googleapis.com",
      "storage.googleapis.com",
      "sts.googleapis.com",
    ],
  ))
}

resource "google_project" "app" {
  provider = google.account

  name            = "Podcast App"
  project_id      = var.project_id
  billing_account = var.billing_account == "" ? null : var.billing_account
  deletion_policy = "PREVENT"
}

resource "google_project_service" "needed" {
  provider = google.account
  for_each = local.services

  project            = google_project.app.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_firestore_database" "main" {
  name                    = "(default)"
  location_id             = var.region
  type                    = "FIRESTORE_NATIVE"
  database_edition        = "STANDARD"
  delete_protection_state = "DELETE_PROTECTION_ENABLED"

  depends_on = [google_project_service.needed]

  lifecycle {
    prevent_destroy = true
  }
}

resource "google_firebaserules_ruleset" "closed" {
  source {
    files {
      name    = "firestore.rules"
      content = file("${path.module}/firestore.rules")
    }
  }

  depends_on = [google_firestore_database.main]

  # Published rules can only be replaced by taking them away first, which would leave the database without any
  # for a moment. So a changed file, even a comment, does nothing until this line is removed on purpose
  lifecycle {
    ignore_changes = [source]
  }
}

resource "google_firebaserules_release" "firestore" {
  name         = "cloud.firestore"
  ruleset_name = google_firebaserules_ruleset.closed.name
}
