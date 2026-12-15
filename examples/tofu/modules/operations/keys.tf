# The key comes from the CLI, because it has to outlive every tofu destroy like the files it protects
data "aws_kms_key" "main" {
  key_id = "alias/coe-${var.code}"
}

# The policy of the key lives in the code, tofu destroy sets it back to the default of the account
resource "aws_kms_key_policy" "main" {
  key_id = data.aws_kms_key.main.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # IAM decides who in the account may use the key, in the lab LabRole and voclabs
        Sid       = "Account"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${local.account}:root" }
        Action    = "kms:*"
        Resource  = "*"
      },
      {
        Sid       = "CloudTrailEncrypt"
        Effect    = "Allow"
        Principal = { Service = "cloudtrail.amazonaws.com" }
        Action    = "kms:GenerateDataKey*"
        Resource  = "*"
        Condition = {
          StringEquals = { "aws:SourceArn" = local.trail_arn }
          StringLike   = { "kms:EncryptionContext:aws:cloudtrail:arn" = "arn:aws:cloudtrail:*:${local.account}:trail/*" }
        }
      },
      {
        Sid       = "CloudTrailDescribe"
        Effect    = "Allow"
        Principal = { Service = "cloudtrail.amazonaws.com" }
        Action    = "kms:DescribeKey"
        Resource  = "*"
      },
    ]
  })
}

# New files in the bucket get the own key, the bucket key saves most of the requests to KMS
resource "aws_s3_bucket_server_side_encryption_configuration" "files" {
  bucket = var.bucket

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = data.aws_kms_key.main.arn
    }
    bucket_key_enabled = true
  }
}
