provider "aws" {
  region = "us-east-1"

  # Every resource that knows tags gets these three
  default_tags {
    tags = {
      course = "coe"
      owner  = var.code
      part   = "5"
    }
  }
}

module "network" {
  source = "./modules/network"
  code   = var.code
}

module "data" {
  source             = "./modules/data"
  code               = var.code
  private_subnet_ids = module.network.private_subnet_ids
  db_group_id        = module.network.db_group_id
}

module "app" {
  source            = "./modules/app"
  code              = var.code
  vpc_id            = module.network.vpc_id
  public_subnet_ids = module.network.public_subnet_ids
  alb_group_id      = module.network.alb_group_id
  web_group_id      = module.network.web_group_id
  db_host           = module.data.db_host
  db_secret_arn     = module.data.db_secret_arn
  bucket            = module.data.bucket
  events_table      = module.data.events_table
  lang              = var.lang
}

# The table of part 3 was imported into the root and lives in the module data since then
moved {
  from = aws_dynamodb_table.events
  to   = module.data.aws_dynamodb_table.events
}
