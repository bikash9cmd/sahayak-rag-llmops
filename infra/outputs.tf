output "api_url" {
  value = module.api.api_url
}

output "function_name" {
  value = module.api.function_name
}

output "errors_alarm_name" {
  value = module.api.errors_alarm_name
}

output "log_group_name" {
  value = module.api.log_group_name
}

output "guardrail_id" {
  value = aws_bedrock_guardrail.input.guardrail_id
}
