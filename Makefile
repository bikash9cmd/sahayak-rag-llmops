ENV ?= dev
REGION ?= ap-southeast-2
export AWS_REGION := $(REGION)
LAUNCHPAD ?= ../launchpad-cicd-aws
STATE_BUCKET ?= $(shell cd $(LAUNCHPAD)/bootstrap && terraform output -raw state_bucket 2>/dev/null)

.PHONY: install test index eval build init apply deploy url ask destroy

install:
	python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt "botocore[crt]"

test:
	.venv/bin/pytest -q

index:            ## embed knowledge/ with Titan -> app/sahayak/index.json
	.venv/bin/python scripts/build_index.py

eval:             ## golden set, in-process against Bedrock
	.venv/bin/python evals/run_evals.py --local

build: index
	$(LAUNCHPAD)/scripts/build.sh app dist/package.zip

init:
	cd infra && terraform init -reconfigure \
	  -backend-config="bucket=$(STATE_BUCKET)" \
	  -backend-config="key=sahayak/$(ENV).tfstate" \
	  -backend-config="region=$(REGION)"

apply: build init
	cd infra && terraform apply -var-file=envs/$(ENV).tfvars

deploy: build
	$(LAUNCHPAD)/scripts/deploy.sh $$(cd infra && terraform output -raw function_name) dist/package.zip \
	  $$(cd infra && terraform output -raw api_url) $$(cd infra && terraform output -raw errors_alarm_name)

url:
	@cd infra && terraform output -raw api_url

ask:              ## make ask Q="How long are prod backups kept?"
	@curl -s -X POST "$$(cd infra && terraform output -raw api_url)/ask" \
	  -H 'Content-Type: application/json' -d '{"question": "$(Q)"}' | python3 -m json.tool

destroy: init
	cd infra && terraform destroy -var-file=envs/$(ENV).tfvars
