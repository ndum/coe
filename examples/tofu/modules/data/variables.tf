variable "code" {
  description = "Personal code for the names"
  type        = string
}

variable "private_subnet_ids" {
  description = "Subnets of the database, without a route to the internet"
  type        = list(string)
}

variable "db_group_id" {
  description = "Security group of the database"
  type        = string
}
