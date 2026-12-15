data "aws_caller_identity" "current" {}

data "aws_region" "current" {}

locals {
  account = data.aws_caller_identity.current.account_id
  region  = data.aws_region.current.region
  # Key policy and bucket policy name the trail before it exists, so its address is built from its name
  trail_arn = "arn:aws:cloudtrail:${local.region}:${local.account}:trail/coe-${var.code}-trail"
}
