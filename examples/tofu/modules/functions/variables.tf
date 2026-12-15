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

variable "origin" {
  description = "Address of the portal, whose pages may read the API in the browser"
  type        = string
}
