.PHONY: test test-all syntax demo clean

test:
	python3 02-small-office-vlan-dmz/validate_network.py
	python3 -m unittest discover -v -s 01-linux-hardening-audit -p 'test_*.py'
	python3 -m unittest discover -v -s 03-ssh-log-analyzer -p 'test_*.py'
	python3 -m unittest discover -v -s 04-backup-integrity-check -p 'test_*.py'
	python3 -m unittest discover -v -s 05-service-health-monitor -p 'test_*.py'
	python3 -m unittest discover -v -s 06-toolchain-inventory -p 'test_*.py'
	python3 -m unittest discover -v -s 07-bsi-grundschutz-check -p 'test_*.py'
	python3 -m unittest discover -v -s 08-posix-perm-auditor -p 'test_*.py'
	python3 -m unittest discover -v -s 10-audit-history-sqlite -p 'test_*.py'
	cd 14-logwache && python3 -m unittest discover -s tests -t . -v
	cd 15-leitstand && python3 -m unittest discover -s tests -t . -v

test-all: test
	cd 09-go-health-probe && go test ./...
	cd 12-dsgvo-pii-sentinel && cargo test --locked
	pwsh -NoProfile -Command "Invoke-Pester -Path 11-windows-baseline-ps/Get-SecurityBaseline.Tests.ps1 -CI"
	pwsh -NoProfile -File 13-ad-attack-surface-mapper/Run-ADAudit.ps1 -Demo

syntax:
	bash -n 01-linux-hardening-audit/audit.sh
	bash -n 06-toolchain-inventory/export_policy.sh
	$(MAKE) -C 06-toolchain-inventory
	$(MAKE) -C 08-posix-perm-auditor

demo: syntax
	@set -e; \
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; \
	mkdir -p "$$tmp/data"; printf 'ok\n' > "$$tmp/data/app.conf"; \
	chmod 666 "$$tmp/data/app.conf"; \
	./06-toolchain-inventory/export_policy \
	  --login-defs 06-toolchain-inventory/fixtures/login.defs \
	  --sshd-config 06-toolchain-inventory/fixtures/sshd_config \
	  --sshd-dir 06-toolchain-inventory/fixtures/sshd_config.d > "$$tmp/draft.json"; \
	python3 07-bsi-grundschutz-check/check_orp4.py "$$tmp/draft.json" --json > "$$tmp/policy_run.json" || true; \
	python3 10-audit-history-sqlite/history_store.py ingest-policy "$$tmp/policy_run.json" --db "$$tmp/demo.db" --host lab01 --captured-at 2026-12-21T10:00:00Z; \
	python3 10-audit-history-sqlite/history_store.py ingest-ssh 03-ssh-log-analyzer/sample_auth.log --db "$$tmp/demo.db" --host lab01 --captured-at 2026-12-21T10:05:00Z; \
	python3 10-audit-history-sqlite/history_store.py top-ssh --db "$$tmp/demo.db" --min-total 5; \
	./08-posix-perm-auditor/perm_audit --path "$$tmp/data"

clean:
	$(MAKE) -C 06-toolchain-inventory clean
	$(MAKE) -C 08-posix-perm-auditor clean
	$(MAKE) -C 09-go-health-probe clean
