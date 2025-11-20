variable "aws_region" {
  type    = string
  default = "eu-central-1"
}

variable "lambda_function_name" {
  type    = string
  default = "fbt-recommender-lambda"
}

variable "recommender_arn" {
  description = "ARN of your FBT recommender in Amazon Personalize"
  type        = string
}

variable "items_csv_bucket" {
  type        = string
  description = "S3 bucket name containing the interactions CSV"
  #default     = "gamor-recommender-systems2"
}

variable "items_csv_key" {
  description = "S3 key (file path) for the interactions CSV"
  type        = string
  #default     = "interactions.csv"
}

variable "top_k" {
  description = "Number of recommended items to return"
  type        = number
  #default     = 5
}
