# DevOps-Enabled Intelligent Smart Parking Management and Infrastructure Automation System

**Student:** ____________________  
**Roll number:** ____________________  
**Course:** BTech CSE / DevOps and Infrastructure Automation  
**Project type:** Individual implementation and demonstration

## 1. Abstract

This project extends an existing Flask and MongoDB Smart Parking Management and Availability Prediction System with an infrastructure automation workflow. Terraform describes and provisions separate Ubuntu application and monitoring servers. Ansible prepares the servers, deploys the existing application with Gunicorn and systemd, and installs Nagios Core/NRPE. Puppet runs in standalone mode to enforce selected application-service and monitoring-agent settings after deployment. Nagios continuously checks host reachability, CPU load, memory, disk, uptime, Flask health, and MongoDB connectivity. The Flask application exposes a real `/health` endpoint and the admin dashboard displays its application and database results. Cloud resources are optional and billable; a local VM demonstration is documented. Tests in this report are plans and expected observations until the student records evidence from their own run.

## 2. Introduction

Manual server setup is difficult to repeat consistently and failures may go unnoticed. Infrastructure as Code, configuration management, and continuous monitoring help make server creation repeatable, reduce configuration drift, and identify service or resource problems. This implementation uses four course tools around a working parking application rather than replacing its operational features.

## 3. Problem Statement

The original web application provides parking workflows and analytics but does not define repeatable server provisioning, automated host configuration, ongoing configuration enforcement, or continuous infrastructure monitoring. An administrator needs to provision application and monitoring hosts, deploy the same application configuration reliably, detect failures, and restore the desired configuration using documented automation.

## 4. Objectives

- Preserve the current parking dashboard, zones, slots, vehicles, sessions, fees, MongoDB data, ML prediction, computer vision, and analytics.
- Provision separate Linux application and Nagios hosts with Terraform variables, outputs, security groups, and state.
- Configure servers and deploy the existing project with a single reusable Ansible playbook and roles.
- Use Puppet desired-state resources to enforce the deployed systemd service and NRPE checks.
- Monitor host reachability, CPU load, memory, disk, uptime, Flask health, and MongoDB connectivity with Nagios.
- Demonstrate each tool and explain its role without claiming tests that have not actually run.

## 5. Existing System

The application is a Python Flask service backed by MongoDB and PyMongo. It has an admin dashboard; parking zone, slot, vehicle, and session management; vehicle entry/exit and fee calculation; OpenCV/YOLO-based detection; a Random Forest availability prediction model; analytics and reports; and a database explorer. The source remains in the existing repository. The web app continues to use the configured `MONGO_URI` and `MONGO_DB_NAME` values.

## 6. Proposed System

The proposed system keeps application and database responsibilities intact and adds automation around the host lifecycle. Terraform creates two Ubuntu EC2 servers and restricts inbound ports. Ansible provisions OS packages, installs project dependencies, copies the repository, writes protected runtime configuration, starts Gunicorn, and configures Nagios. Puppet runs later to detect and correct drift in specific resources. Nagios polls the application host and presents state changes in its web dashboard. Recovery remains an administrator action; Nagios does not trigger Puppet or Ansible automatically.

## 7. System Architecture

```mermaid
flowchart TD
    Admin[Administrator / controller] --> Terraform[Terraform]
    Terraform --> AppVM[Ubuntu application server]
    Terraform --> NagiosVM[Ubuntu monitoring server]
    Admin --> Ansible[Ansible playbook]
    Ansible --> AppVM
    Ansible --> NagiosVM
    Puppet[Standalone Puppet apply] --> AppVM
    AppVM --> Flask[Flask and Gunicorn]
    Flask --> Mongo[(Existing MongoDB service)]
    NagiosVM -->|NRPE resource and health checks| AppVM
    NagiosVM --> Dashboard[Nagios web dashboard]
    Admin --> Dashboard
```

Communication uses SSH from the controller to both servers, HTTP from the administrator browser to the app/Nagios demos, and NRPE TCP port 5666 from the monitoring server to the application server. MongoDB connectivity is from the app host to the URI stored in the protected environment file. Terraform security groups and UFW restrict the relevant inbound paths.

## 8. Technologies and Tools

Python 3, Flask, Gunicorn, MongoDB, PyMongo, HTML, CSS, JavaScript, Bootstrap, OpenCV, YOLO, scikit-learn, Ubuntu Server 24.04, Terraform, AWS EC2/VPC/security groups, Ansible, Puppet Agent in standalone mode, Nagios Core, NRPE, systemd, UFW, and Git.

## 9. Role of Terraform

Terraform is the Infrastructure as Code layer. The root module discovers the default VPC, a Canonical Ubuntu 24.04 AMI, and a subnet; creates separate application and monitoring security groups; then calls the reusable `modules/server` module twice. The module creates encrypted gp3 root volumes, enables IMDSv2, applies tags, and creates EC2 instances. `variables.tf` contains region, admin CIDR, SSH key-pair name, instance types, subnet override, and app disk size. `outputs.tf` exports addresses and URLs for inventory setup.

The example uses a local Terraform backend because it is an individual student demonstration. State is required to map configuration to created cloud resources and must not be deleted or committed. A production or team deployment should use an access-controlled remote backend with state locking. The EC2 resources can incur charges; AWS free-tier availability is not guaranteed.

Commands: `terraform fmt -recursive` formats HCL; `terraform init` installs the provider and initializes state; `terraform validate` checks the configuration; `terraform plan -out=tfplan` previews and saves proposed actions; `terraform apply tfplan` performs the reviewed plan; `terraform output` displays addresses; and `terraform destroy` removes demo resources after reviewing the destruction plan.

## 10. Role of Ansible

Ansible is the initial configuration and deployment tool. It connects over SSH using the inventory. The `common` role installs Python, build dependencies, Git, curl, and UFW on both hosts and allows SSH before enabling the firewall. The `app` role creates a restricted service account, copies the existing application while excluding local secrets and caches, creates a virtual environment, installs `requirements.txt`, writes `/etc/smartparking.env` with mode `0640`, initializes the database schema/indexes, and starts a Gunicorn systemd service. A final URI check and assertion require MongoDB connectivity. The `nagios_agent` role installs NRPE and plugins on the app host and restricts access to the monitoring host. The `nagios_server` role installs Nagios Core/Apache, installs host/service definitions, validates the configuration, and starts services.

MongoDB installation is intentionally not duplicated: Ansible connects to the configured existing MongoDB deployment. The MongoDB URI and Flask secret are held in a local Ansible Vault file ignored by Git. The project includes a single entry playbook at `devops/ansible/playbooks/site.yml`, an inventory template, role tasks, handlers, and templates.

## 11. Role of Puppet

Puppet demonstrates ongoing desired-state configuration in standalone mode; there is no Puppet master. `manifests/app.pp` includes `smartparking::app`. Its resources ensure the `smartparking` group and service user exist, Python is installed, `/opt/smartparking` has expected ownership and mode, the systemd unit has expected content, systemd reloads after unit changes, and `smartparking` is enabled and running. `manifests/nagios_agent.pp` includes `smartparking::nagios_agent`, which ensures the NRPE package, custom health plugin, NRPE drop-in, and service are present.

Resource purposes: `package` enforces package installation; `group`/`user` enforce the service identity; `file` enforces directories/configuration/permissions; `exec` reloads systemd only when notified by a changed unit; `service` enforces the running and enabled state. `puppet apply --noop` previews changes. Stopping the service or changing the unit mode creates drift; a normal apply should restore the service and mode. Puppet does not manage MongoDB credentials or the protected environment file.

## 12. Role of Nagios

Nagios Core runs on the monitoring host, serves its dashboard through Apache, and polls the app host through NRPE. The host check detects network availability. `check_load` evaluates 1-, 5-, and 15-minute CPU load averages (warning `1.5,1.0,0.8`; critical `3.0,2.0,1.5`). `check_disk` warns below 20% root free space and becomes critical below 10%. The custom memory check warns below 20% available and becomes critical below 10%. The uptime check warns during the first five minutes after boot.

The custom Python plugin requests the local Flask `/health` endpoint. It reads JSON from successful and HTTP 503 responses, returning Nagios exit code 0 for OK and 2 for CRITICAL; network/invalid responses are CRITICAL. Its `application` check reports Flask reachability and its `database` check reports the result of the real PyMongo ping. Database monitoring therefore measures application-to-database connectivity, not the remote MongoDB host's operating-system process. Nagios dashboard state changes are configured; outbound email requires a separate mail transport and recipient configuration and is not claimed as installed.

## 13. Implementation Steps

1. Install Terraform, AWS CLI, and Ansible on an Ubuntu/WSL controller; configure AWS credentials outside the repository.
2. Set `admin_cidr` and the existing SSH key-pair name in a private `terraform.tfvars`; review costs.
3. Run Terraform format, init, validate, plan, and apply; record the two output IPs.
4. Update Ansible inventory with the IPs and SSH key path. Create `deployment.yml` from its example, enter the reachable MongoDB URI and a random Flask secret, then encrypt it with Ansible Vault.
5. Install the declared Ansible collection and run the syntax check, connectivity ping, and main playbook.
6. Confirm the application systemd service and `/health` response on the app host.
7. Copy the Puppet module to the app host, install Puppet Agent, preview with `--noop`, then apply the app and NRPE manifests.
8. Set the Nagios dashboard password on the monitor host, validate its configuration, and inspect host/service state at `/nagios4`.
9. Run disposable-host tests for service outage, database connectivity, resource thresholds, and Puppet drift. Record actual outputs and screenshots.
10. Destroy cloud resources after the demonstration and confirm the resources are removed.

Full commands and explanations are in [the DevOps lab guide](README.md).

## 14. Configuration Files and Commands

| File | Purpose |
| --- | --- |
| `devops/terraform/versions.tf` | Minimum Terraform version, AWS provider source/version, region provider. |
| `devops/terraform/variables.tf` | Parameterized region, CIDR, key name, instance sizing, subnet, and app volume. |
| `devops/terraform/main.tf` | VPC/AMI discovery, app and monitoring ingress/egress security groups, two server module calls. |
| `devops/terraform/modules/server/` | Reusable EC2 instance, encrypted disk, IMDSv2, tags, input/output declarations. |
| `devops/terraform/outputs.tf` | Server IPs and demo URLs. |
| `devops/ansible/inventory/hosts.ini` | App and Nagios hosts plus SSH connection defaults. |
| `devops/ansible/playbooks/site.yml` | Single ordered playbook invoking common, app, Nagios agent, and Nagios server roles. |
| `devops/ansible/roles/` | Idempotent task files, handlers, and deployment templates. |
| `devops/nagios/config/` and `devops/nagios/plugins/` | Dedicated Nagios host/service template and canonical custom monitoring plugin sources. |
| `devops/ansible/vars/deployment.example.yml` | Non-secret template for database URI, Flask key, port, CIDR, and paths. |
| `devops/puppet/manifests/` | Standalone Puppet entry manifests. |
| `devops/puppet/modules/smartparking/` | Puppet classes, systemd/NRPE templates, and the health plugin. |
| `app.py` | `/health` JSON API. It reports application state, live database ping, and UTC check time; returns 503 when database connectivity fails. |
| `templates/dashboard.html` | Live service health panel, refreshed every 30 seconds from `/health`. |

Important command locations are specified in the lab guide: Terraform/Ansible commands run on the controller; `systemctl`, `curl` to localhost, Puppet apply, and local NRPE commands run on the app host; Nagios validation, password setup, and dashboard inspection run on the monitor host.

## 15. Testing and Results

The repository includes focused unit tests in `tests/test_health.py` for healthy and database-unavailable responses and `tests/test_nagios_plugin.py` for Nagios plugin exit behavior. Run them with `python -m unittest discover -s tests -v` inside the project Python environment.

The following are planned practical tests. They are **not reported as passed** until the student runs them and records observed evidence:

| Test | Expected result | Actual result |
| --- | --- | --- |
| Terraform validation | Configuration formats and validates with the AWS provider. | Passed locally: `terraform fmt -check -recursive` and `terraform validate`. `terraform init -backend=false` initialized the provider. No plan/apply was run; AWS CLI is missing in WSL and no AWS resources were created. |
| Ansible syntax | The single playbook and roles parse. | Passed locally with explicit `ANSIBLE_CONFIG` and `ANSIBLE_ROLES_PATH`. No remote deployment was run because real server addresses and encrypted deployment variables are not configured. |
| Puppet syntax | Entry manifests and module classes parse. | Passed locally with `puppet parser validate`. Puppet was not applied to a Linux app host, so drift correction remains a practical demo step. |
| Nagios plugin unit tests | Plugin returns expected OK/CRITICAL codes for healthy, database-down, and unreachable responses. | Passed locally: 3 tests. These use mocked HTTP responses and do not prove a running Nagios installation. |
| Flask health unit tests | Unit tests confirm 200/503 contracts. | Passed locally: 2 tests using mocked database results. |
| Local application and MongoDB | Flask health and dashboard routes respond using the configured database. | Passed locally: `/health`, `/`, `/api/dashboard/stats`, and `/api/dashboard/recent_sessions` returned HTTP 200; `/health` reported MongoDB `ok`. |
| Runtime dependencies | Project requirements install and imports succeed. | Passed in the Python 3.12 `.venv`; `pip check` found no broken requirements, and Flask, PyMongo, OpenCV, Torch, Torchvision, and Ultralytics imported successfully. |

Do not replace these values with expected output. Add your own commands, date, actual state, and screenshot filenames after testing.

## 16. Screenshot Plan

Capture genuine screenshots of: Terraform plan and apply summary; Terraform outputs; Ansible play recap; app `/health` response; Smart Parking dashboard including its service health panel; Nagios dashboard when all checks are OK; Nagios after a deliberately induced app/database/resource problem; Puppet `--noop` output; Puppet correction output; and `systemctl` after recovery. Redact public IPs if required by course policy, all passwords/tokens, database usernames, and AWS account details.

## 17. Advantages

- Preserves the existing parking features and database model.
- Repeats server deployment through a single Ansible playbook.
- Separates infrastructure provisioning, first-time configuration, ongoing enforcement, and monitoring responsibilities.
- Uses real health results and explicit warning/critical thresholds.
- Keeps secrets and local Terraform state out of version control.
- Supports a local VM demonstration without requiring the student to apply paid cloud resources.

## 18. Limitations

- The AWS configuration requires an account, credentials, default VPC/subnet, SSH key pair, and can incur costs.
- Local-only VM creation is manual; Terraform in this repository targets AWS.
- The application connects to an existing MongoDB deployment; Ansible does not install MongoDB.
- The demo uses plain HTTP and a direct Flask port, not a production reverse proxy/TLS/authentication design.
- Email alert delivery is not configured. Nagios presents state changes in the web dashboard.
- Nagios's database check tests the app's MongoDB connectivity, not the database host's operating-system service state.
- ML and YOLO inference can require more RAM, disk, and CPU than a small demonstration instance provides.
- Cloud provisioning, remote Ansible deployment, Puppet drift correction, and live Nagios alert tests have not been performed in the current authoring environment.

## 19. Future Scope

- Add a secure remote Terraform backend and separate development/production workspaces.
- Add HTTPS with a reverse proxy, authentication, and a secrets manager.
- Add a dedicated, privately networked MongoDB host or managed database with backups and least-privilege users.
- Configure email or webhook notifications with credentials stored securely.
- Add direct MongoDB service/process monitoring when the database is self-hosted.
- Add CI validation for Terraform, Ansible, Puppet, Python tests, and Nagios configuration.
- Add controlled recovery automation only after defining authorization, idempotency, and incident safeguards.

## 20. Conclusion

This design turns the existing Smart Parking application into a DevOps course project while keeping its parking and analytics behavior in place. Terraform describes infrastructure, Ansible deploys it, Puppet enforces selected desired state, and Nagios reports service/resource health. Local application, MongoDB, plugin, and configuration validations passed. Cloud provisioning and remote Linux demonstrations still require the student's AWS CLI credentials, host inventory, and protected deployment variables; those tests must be run and documented before presenting the remote workflow as completed.