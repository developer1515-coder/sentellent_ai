variable "name_prefix"     { type = string }
variable "environment"     { type = string }
variable "api_domain"      { type = string }
variable "certificate_arn" { type = string; default = "" }

output "cloudfront_domain_name" { value = aws_cloudfront_distribution.frontend.domain_name }
output "distribution_id"        { value = aws_cloudfront_distribution.frontend.id }
output "s3_bucket_name"         { value = aws_s3_bucket.frontend.bucket }
