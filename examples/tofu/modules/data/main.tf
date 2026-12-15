data "aws_caller_identity" "current" {}

# The bucket of part 3 comes from the CLI, OpenTofu only reads it and leaves its settings alone
data "aws_s3_bucket" "files" {
  bucket = "coe-${var.code}-files-${data.aws_caller_identity.current.account_id}"
}

# The table of part 3, taken over with an import block in chapter 5.2
resource "aws_dynamodb_table" "events" {
  name         = "coe-${var.code}-events"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "day"
  range_key    = "at"

  attribute {
    name = "day"
    type = "S"
  }

  attribute {
    name = "at"
    type = "S"
  }
}

resource "aws_db_subnet_group" "db" {
  name        = "coe-${var.code}-db"
  description = "Private subnets of coe-${var.code}-vpc"
  subnet_ids  = var.private_subnet_ids
}

# The newest manual snapshot of the database, from assignment 4 or from the last tofu destroy
data "aws_db_snapshot" "latest" {
  db_instance_identifier = "coe-${var.code}-db"
  snapshot_type          = "manual"
  most_recent            = true
}

# The time of the apply that builds the stack names the final snapshot. terraform_data keeps it, so later
# plans stay empty, and after an import of the database the next apply writes the name into the state
resource "terraform_data" "created" {
  input = timestamp()

  lifecycle {
    ignore_changes = [input]
  }
}

resource "aws_db_instance" "db" {
  identifier                  = "coe-${var.code}-db"
  snapshot_identifier         = data.aws_db_snapshot.latest.id
  instance_class              = "db.t4g.micro"
  storage_type                = "gp2"
  storage_encrypted           = true
  multi_az                    = false
  db_subnet_group_name        = aws_db_subnet_group.db.name
  vpc_security_group_ids      = [var.db_group_id]
  publicly_accessible         = false
  backup_retention_period     = 7
  manage_master_user_password = true
  apply_immediately           = true
  copy_tags_to_snapshot       = true

  # tofu destroy keeps the data in a snapshot with the time in its name, the next apply starts from it
  skip_final_snapshot       = false
  final_snapshot_identifier = "coe-${var.code}-db-${formatdate("YYYYMMDD-hhmm", terraform_data.created.output)}"

  lifecycle {
    # The snapshot only matters once, when the database is created
    ignore_changes = [snapshot_identifier]
  }
}
