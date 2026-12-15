variable "code" {
  description = "Personal code for the names"
  type        = string
}

variable "bucket" {
  description = "Bucket for the files of the members"
  type        = string
}

variable "events_table" {
  description = "Table of the events"
  type        = string
}

variable "log_group" {
  description = "Log group of the portal"
  type        = string
}

variable "topic_arn" {
  description = "Topic that receives the alarms"
  type        = string
}
