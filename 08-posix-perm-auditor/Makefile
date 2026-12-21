CC ?= gcc
CFLAGS ?= -std=c11 -Wall -Wextra -Werror -Wpedantic -O2

.PHONY: all test clean

all: perm_audit

perm_audit: perm_audit.c
	$(CC) $(CFLAGS) -o $@ $<

test: perm_audit
	python3 -m unittest -v test_perm_audit.py

clean:
	rm -f perm_audit
