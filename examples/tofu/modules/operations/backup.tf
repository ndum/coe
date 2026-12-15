data "aws_iam_role" "lab" {
  name = "LabRole"
}

# The vault comes from the CLI, because the recovery points in it have to outlive every tofu destroy
data "aws_backup_vault" "main" {
  name = "coe-${var.code}"
}

resource "aws_backup_plan" "daily" {
  name = "coe-${var.code}"

  rule {
    rule_name         = "daily"
    target_vault_name = data.aws_backup_vault.main.name
    schedule          = "cron(0 5 * * ? *)"

    lifecycle {
      delete_after = 7
    }
  }
}

# AWS Backup works with LabRole. The address of the table is built from its name, because the table
# may not exist yet when OpenTofu plans the first build
resource "aws_backup_selection" "events" {
  name         = "coe-${var.code}-events"
  plan_id      = aws_backup_plan.daily.id
  iam_role_arn = data.aws_iam_role.lab.arn
  resources    = ["arn:aws:dynamodb:${local.region}:${local.account}:table/${var.events_table}"]
}
