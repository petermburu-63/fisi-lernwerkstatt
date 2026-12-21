.PHONY: test syntax clean

test:
	python3 02-small-office-vlan-dmz/validate_network.py
	python3 -m unittest discover -v -s 01-linux-hardening-audit -p 'test_*.py'
	python3 -m unittest discover -v -s 03-ssh-log-analyzer -p 'test_*.py'
	python3 -m unittest discover -v -s 04-backup-integrity-check -p 'test_*.py'
	python3 -m unittest discover -v -s 05-service-health-monitor -p 'test_*.py'
	python3 -m unittest discover -v -s 06-toolchain-inventory -p 'test_*.py'
	python3 -m unittest discover -v -s 07-bsi-grundschutz-check -p 'test_*.py'

syntax:
	bash -n 01-linux-hardening-audit/audit.sh
	bash -n 06-toolchain-inventory/export_policy.sh
	$(MAKE) -C 06-toolchain-inventory

clean:
	$(MAKE) -C 06-toolchain-inventory clean
