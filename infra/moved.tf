# The project was first set up from a private copy of this code, with other names. This keeps Terraform from
# making everything again. It can go once the first run with this folder is through.
moved {
  from = google_project_service.dienste
  to   = google_project_service.needed
}

moved {
  from = google_firestore_database.standard
  to   = google_firestore_database.main
}

moved {
  from = google_firebaserules_ruleset.gesperrt
  to   = google_firebaserules_ruleset.closed
}
