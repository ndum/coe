output "db_host" {
  value = aws_db_instance.db.address
}

output "db_secret_arn" {
  value = aws_db_instance.db.master_user_secret[0].secret_arn
}

output "bucket" {
  value = data.aws_s3_bucket.files.id
}

output "events_table" {
  value = aws_dynamodb_table.events.name
}
