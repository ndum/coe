terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # The bucket for the state comes from the AWS CLI, because the lab does not let OpenTofu create buckets
  backend "s3" {
    bucket       = "coe-abc-tfstate-123456789012"
    key          = "portal/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
