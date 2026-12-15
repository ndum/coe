output "key_arn" {
  value = data.aws_kms_key.main.arn
}

output "trail" {
  value = aws_cloudtrail.main.name
}
