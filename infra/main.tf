# Sahayak infrastructure. The Lambda + API + alarms come from Launchpad's
# reusable module (pinned to a tag), so every project ships the same way.

terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  backend "s3" {
    use_lockfile = true
    encrypt      = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project     = "sahayak"
      Environment = var.environment
      ManagedBy   = "terraform"
      Repo        = "bikash9cmd/sahayak-rag-llmops"
    }
  }
}

data "aws_caller_identity" "current" {}

# ---------- Guardrail: checks the user's question before the model sees it ----------

resource "aws_bedrock_guardrail" "input" {
  name                      = "sahayak-${var.environment}"
  description               = "Blocks prompt attacks and personal data in questions to Sahayak."
  blocked_input_messaging   = "Sorry, I can't help with that request."
  blocked_outputs_messaging = "Sorry, I can't help with that request."

  content_policy_config {
    filters_config {
      type            = "PROMPT_ATTACK" # jailbreaks and "ignore your instructions"
      input_strength  = "HIGH"
      output_strength = "NONE"
    }
  }

  sensitive_information_policy_config {
    pii_entities_config {
      type   = "EMAIL"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "PHONE"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "CREDIT_DEBIT_CARD_NUMBER"
      action = "BLOCK"
    }
    pii_entities_config {
      type   = "AWS_SECRET_KEY"
      action = "BLOCK"
    }
  }
}

resource "aws_bedrock_guardrail_version" "input" {
  guardrail_arn = aws_bedrock_guardrail.input.guardrail_arn
  description   = "Managed by Terraform"
}

# ---------- Least-privilege permissions for the function ----------

data "aws_iam_policy_document" "bedrock" {
  statement {
    sid     = "InvokeOnlyTheseModels"
    actions = ["bedrock:InvokeModel"]
    resources = [
      "arn:aws:bedrock:${var.region}::foundation-model/${var.embed_model_id}",
      # Cross-region inference profile + the underlying model in the regions it may route to.
      "arn:aws:bedrock:${var.region}:${data.aws_caller_identity.current.account_id}:inference-profile/${var.chat_model_id}",
      "arn:aws:bedrock:*::foundation-model/${replace(var.chat_model_id, "/^[a-z]+\\./", "")}",
    ]
  }
  statement {
    sid       = "UseOurGuardrail"
    actions   = ["bedrock:ApplyGuardrail"]
    resources = [aws_bedrock_guardrail.input.guardrail_arn]
  }
}

module "api" {
  source = "git::https://github.com/bikash9cmd/launchpad-cicd-aws.git//modules/lambda-api?ref=v1.2.0"

  name                = "sahayak"
  environment         = var.environment
  package_path        = var.package_path
  handler             = "sahayak.main.handler"
  memory_mb           = 512
  timeout_seconds     = 30
  latency_p95_ms      = 8000
  throttle_rate       = 2 # every request costs model tokens: keep it low
  throttle_burst      = 5
  alarm_email         = var.alarm_email
  attach_extra_policy = true
  extra_policy_json   = data.aws_iam_policy_document.bedrock.json

  environment_variables = {
    CHAT_MODEL_ID     = var.chat_model_id
    EMBED_MODEL_ID    = var.embed_model_id
    GUARDRAIL_ID      = aws_bedrock_guardrail.input.guardrail_id
    GUARDRAIL_VERSION = aws_bedrock_guardrail_version.input.version
  }
}
