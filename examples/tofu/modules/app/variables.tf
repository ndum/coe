variable "code" {
  description = "Personal code for the names"
  type        = string
}

variable "vpc_id" {
  description = "VPC of the target group"
  type        = string
}

variable "public_subnet_ids" {
  description = "Subnets of the load balancer and the instances"
  type        = list(string)
}

variable "alb_group_id" {
  description = "Security group of the load balancer"
  type        = string
}

variable "web_group_id" {
  description = "Security group of the instances"
  type        = string
}

variable "db_host" {
  description = "Endpoint of the database"
  type        = string
}

variable "db_secret_arn" {
  description = "Secret with the password of the database"
  type        = string
}

variable "bucket" {
  description = "Bucket for the files of the portal"
  type        = string
}

variable "events_table" {
  description = "Table for the events of the portal"
  type        = string
}

variable "lang" {
  description = "Language of the portal, de or en"
  type        = string
}
