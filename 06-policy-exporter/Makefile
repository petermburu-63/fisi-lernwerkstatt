.PHONY: all test clean

all: export_policy

export_policy: export_policy.c
	gcc -std=c11 -Wall -Wextra -Werror -Wpedantic -O2 -o $@ $<

test:
	python3 -m unittest -v test_export_policy.py

clean:
	rm -f export_policy
