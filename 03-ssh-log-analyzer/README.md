# 03-ssh-log-analyzer

Read-only Python 3 script that parses Linux `auth.log` files, counts failed SSH logins per IPv4 address, flags suspected brute-force sources above a configurable threshold, and highlights accepted **password** logins vs. **public-key** logins.

## Run

```bash
python3 analyze_ssh.py sample_auth.log --threshold 5
```
