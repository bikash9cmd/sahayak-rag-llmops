variable "region" {
  type    = string
  default = "ap-southeast-2"
}

variable "environment" {
  type = string
}

variable "package_path" {
  type    = string
  default = "../dist/package.zip"
}

variable "alarm_email" {
  type    = string
  default = ""
}

variable "chat_model_id" {
  description = "Bedrock model or inference profile. Changing it re-runs the eval gate like any other change."
  type        = string
  default     = "apac.amazon.nova-lite-v1:0"
}

variable "embed_model_id" {
  type    = string
  default = "amazon.titan-embed-text-v2:0"
}
