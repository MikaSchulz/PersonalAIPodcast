#!/usr/bin/env bash
# Runs a command of main.py on Google Cloud, waits for it and shows what it printed.
#
#   scripts/cloud.sh plan private/order.yaml            # uploads the order and the profile, then makes the plan
#   scripts/cloud.sh change <episode> "Less history"
#   scripts/cloud.sh continue <episode> --yes
#   scripts/cloud.sh check
#   scripts/cloud.sh get <episode>                      # copies an episode into private/episodes/
#
# Needs `gcloud auth login` once, and PODCAST_PROJECT with the ID of the Google Cloud project.
set -euo pipefail
cd "$(dirname "$0")/.."

project=${PODCAST_PROJECT:?Set PODCAST_PROJECT to the ID of the Google Cloud project}
region=${PODCAST_REGION:-europe-west1}
bucket="gs://$project-episodes"
[ $# -gt 0 ] || { sed -n '2,11p' "$0"; exit 2; }

if [ "$1" = get ]; then
    mkdir -p private/episodes
    exec gcloud storage cp --recursive "$bucket/private/episodes/${2:?Which episode?}" private/episodes/
fi
if [ "$1" = plan ]; then
    for file in "${2:?Which order?}" private/profile.yaml; do
        [ ! -f "$file" ] || gcloud storage cp "$file" "$bucket/$file"
    done
fi

# gcloud splits arguments at commas, unless another separator is named between two ^
arguments=$(printf '%s~~' "$@")
status=0
run=$(gcloud run jobs execute podcast --project "$project" --region "$region" \
    --args "^~~^${arguments%\~\~}" --wait --format 'value(metadata.name)') || status=$?
# A run that failed does not say its name
[ -n "$run" ] || run=$(gcloud run jobs describe podcast --project "$project" --region "$region" \
    --format 'value(status.latestCreatedExecution.name)')

sleep 5  # messages take a moment to arrive
gcloud logging read "resource.type=\"cloud_run_job\" AND labels.\"run.googleapis.com/execution_name\"=\"$run\"" \
    --project "$project" --location "$region" --bucket podcast --view _AllLogs \
    --freshness 2h --limit 1000 --order asc --format 'value(textPayload)'
exit "$status"
