.PHONY: audit test
audit:
	bash scripts/audit.sh
test:
	bash -n scripts/audit.sh
	bash tests/audit.sh
