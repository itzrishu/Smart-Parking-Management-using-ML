# Nagios Source Files

`config/smartparking.cfg.j2` is the Nagios Core host/service configuration rendered on the monitoring server by Ansible. `plugins/` contains the check scripts copied to the app host and called by NRPE.

- `check_app_health.py` reads JSON from `/health`; exit codes are 0 for OK and 2 for CRITICAL.
- `check_memory.sh` warns below 20% memory available and becomes critical below 10%; exit codes follow Nagios conventions (0 OK, 1 WARNING, 2 CRITICAL, 3 UNKNOWN).
- `check_uptime.sh` warns during the first 300 seconds after boot and then reports OK.

Ansible deploys these canonical source files. Puppet keeps matching copies inside `puppet/modules/smartparking/files` because Puppet's `puppet:///modules/...` file server serves from a module's own `files/` directory. Keep both copies synchronized when changing a plugin. From the repository root, compare the mirrors with:

```bash
cmp devops/nagios/plugins/check_app_health.py devops/puppet/modules/smartparking/files/check_app_health.py
cmp devops/nagios/plugins/check_memory.sh devops/puppet/modules/smartparking/files/check_memory.sh
cmp devops/nagios/plugins/check_uptime.sh devops/puppet/modules/smartparking/files/check_uptime.sh
```