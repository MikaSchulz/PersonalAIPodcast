# Google Cloud

Terraform code for everything the podcast has on Google Cloud: a database, a private bucket, the job that makes episodes, and the rights around them. Why it is built like this: [0022](../docs/decisions/0022-episodes-as-cloud-run-jobs.md) and [0036](../docs/decisions/0036-google-cloud-set-up-with-terraform.md).

| File | Holds |
| --- | --- |
| [main.tf](main.tf) | the project and the free database |
| [episodes.tf](episodes.tf) | bucket, job, images, messages, warning mails |
| [github.tf](github.tf) | how GitHub brings new versions without a key |

Your IDs go into `terraform.tfvars` and the state into `private/infra/`. Git ignores both. **Do not delete the state:** without it, Terraform no longer knows what exists.

## Look and change

You need [Terraform](https://developer.hashicorp.com/terraform/install) and the [gcloud CLI](https://cloud.google.com/sdk/docs/install).

```
cd infra
cp terraform.tfvars.example terraform.tfvars   # then fill it in
gcloud auth login
export GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token)
terraform init
terraform plan -out=new.tfplan                 # only shows what would change
terraform apply new.tfplan                     # does exactly what was shown
```

## Set up once

1. **Free part:** run the commands above without `billing_account`.
2. **Everything else:** add `billing_account` and run them again. Google limits how many projects one billing account can have, for a small account to five. The job starts with an example image from Google.
3. **Spend cap:** Terraform cannot set it yet. Open [Budgets & alerts](https://console.cloud.google.com/billing/budgets), create a budget for this one project and the service "Cloud Run", per month, and choose the spend cap, or use [Google's interface](https://docs.cloud.google.com/billing/docs/how-to/budget-api-spend-cap). Google then [pauses Cloud Run](https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps) at the amount, with a delay. It counts before discounts, so free seconds probably use it up too: 30 runs of 30 minutes would count as about $1.
4. **Claude:** in the [Claude Console](https://platform.claude.com/keys/workload-identity), connect the job as described for [Google Cloud](https://platform.claude.com/docs/en/manage-claude/wif-providers/gcp). It asks for what `terraform output job_identity` shows. Put the IDs you get into `claude` and apply again.
5. **GitHub:** protect `main` first, because whoever can change it changes the program that reads your files. Then save each line of `terraform output github_variables` as a [variable of the repository](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables), not as a secret. They show up in the public log of the deployment, which does no harm without your sign-in. From then on, every merge is deployed.
6. **Test:** `PODCAST_PROJECT=<project> scripts/cloud.sh check`. Wait about 20 minutes after step 2 first: in our first run, 4 minutes after setting it up, half of the messages still went to Google's own place outside the region.

## What limits the cost

| | Stops at an amount | Warns by mail |
| --- | --- | --- |
| Cloud Run | yes, with the spend cap from step 3 | yes |
| Bucket, images, database | no | yes |
| Claude | the limit per episode in [config.yaml](../config.yaml), and the credit without auto-reload | no |

Expected amounts are in [docs/costs.md](../docs/costs.md).
