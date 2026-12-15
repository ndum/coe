variable "code" {
  description = "Your personal code, as in the names of your resources"
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,11}$", var.code))
    error_message = "The code starts with a letter and has 2 to 12 lowercase letters or digits."
  }
}

variable "lang" {
  description = "Language of the portal, de or en"
  type        = string
  default     = "de"

  validation {
    condition     = contains(["de", "en"], var.lang)
    error_message = "The portal speaks de or en."
  }
}
