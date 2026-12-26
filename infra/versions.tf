# The state names real resources, so it stays in the ignored folder private/ on the owner's computer.
terraform {
  required_version = ">= 1.9"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
  }

  backend "local" {
    path = "../private/infra/terraform.tfstate"
  }
}

# Sign-in: GOOGLE_OAUTH_ACCESS_TOKEN from `gcloud auth print-access-token`, see README.md. No key is stored.
provider "google" {
  project = var.project_id
  region  = var.region

  # Some interfaces want to know which project a request belongs to
  billing_project       = var.project_id
  user_project_override = true
}

# The project itself, its services and its billing are set up before the project can answer for requests
provider "google" {
  alias  = "account"
  region = var.region
}
