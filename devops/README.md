# Smart Parking DevOps Lab Guide

This guide adds infrastructure automation around the existing Flask/MongoDB application. The web application is not replaced. Terraform creates two Ubuntu servers, Ansible performs their first configuration and deployment, Puppet enforces selected long-running settings, and Nagios checks the application host.

## Architecture

```mermaid
flowchart LR
    Student[Administrator] -->|Terraform| AWS[AWS VPC and security groups]
    AWS --> App[Ubuntu app server]
    AWS --> Monitor[Ubuntu Nagios server]
    Student -->|Ansible over SSH| App
    Student -->|Ansible over SSH| Monitor
    App --> Flask[Existing Flask app and /health]
    Flask --> Mongo[(Existing MongoDB deployment)]
    Monitor -->|NRPE 5666| App
    Monitor -->|Nagios Core dashboard| Student
    Puppet[Puppet standalone apply] -->|enforces service and NRPE config| App
```

| Tool | Responsibility in this project |
| --- | --- |
| Terraform | Creates the AWS app and monitoring EC2 instances and restricts inbound network access. |
| Ansible | Installs server packages, copies and deploys this existing app, configures its service, firewall, NRPE agent, and Nagios Core. |
| Puppet | Runs in standalone mode after deployment and restores the app systemd unit/service and NRPE check configuration if they drift. |
| Nagios Core | Polls host reachability and NRPE checks for CPU load, memory, disk, uptime, Flask, and MongoDB connectivity. |

Nagios reports failures in its dashboard. This implementation does not automatically invoke Ansible or Puppet in response to an alert.

## Before You Start

### Cloud option

You need an AWS account, an existing EC2 key pair, Terraform 1.5 or later, AWS CLI, Ansible on a Linux/WSL controller, and an Ubuntu 24.04 MongoDB deployment reachable by the app server. AWS may charge for instances, EBS storage, and data transfer; `t3.micro` is used for monitoring and `t3.small` plus a 30 GiB disk for the app. Free-tier eligibility is account- and region-dependent, so check the AWS pricing page before applying. Do not expose SSH or the app to `0.0.0.0/0`.

### Local demonstration option

If cloud resources are unavailable, create two Ubuntu 24.04 VMs with VirtualBox or another hypervisor: app VM (2 vCPU, 4 GiB RAM, 30 GiB disk) and monitoring VM (1 vCPU, 2 GiB RAM, 20 GiB disk). Give them reachable private IPs and SSH access from your Linux/WSL controller. Use the same Ansible, Puppet, and Nagios steps below, and set the MongoDB URI to a database reachable from the app VM. Terraform in this repository targets AWS; in this local-only mode, review and validate the Terraform configuration without applying it. The VMs are created by the hypervisor, not by Terraform.

## Controller Installation

Run these commands in **Ubuntu 24.04 on WSL or a Linux controller**, not in PowerShell and not on the target servers. They install the client-side tools.

```bash
sudo apt update
sudo apt install -y ansible-core awscli curl gnupg software-properties-common rsync
curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
ARCH=$(dpkg --print-architecture)
CODENAME=$(. /etc/os-release && printf '%s' "$VERSION_CODENAME")
echo "deb [arch=${ARCH} signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com ${CODENAME} main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update
sudo apt install -y terraform
terraform version
ansible --version
```

The first `apt` commands install Ansible, AWS CLI, and tools needed to register HashiCorp's package repository. The `curl | gpg` command installs HashiCorp's signing key; the `echo ... tee` command registers its Ubuntu package source. The last commands install and print versions of Terraform and Ansible.

Configure AWS credentials in the controller account. Enter credentials directly into the local prompt; never put access keys in this repository:

```bash
aws configure
aws sts get-caller-identity
```

`aws configure` stores credentials under your home directory (normally `~/.aws/credentials`). The identity command confirms the selected account. Use a least-privilege student account and do not paste secret values into chat or source files.

## 1. Provision Infrastructure with Terraform

From the controller, change to `devops/terraform`. Copy the example values and edit them:

```bash
cd /mnt/c/Users/shubh/OneDrive/Desktop/nosql2/devops/terraform
cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
```

Set `admin_cidr` to your public IPv4 address followed by `/32`, and set `ssh_key_name` to the name of an EC2 key pair that already exists in the selected region. Keep its private key outside the repository. `aws_region` selects the region; instance types, disk sizes, and `app_port` can be changed to suit your setup. If changing `app_port` from 5000, use the same `flask_port` value in the Ansible deployment variables and update the port in Puppet's `smartparking.service.erb` and `nrpe.cfg.erb` templates before running Puppet. The default security group permits SSH and the app only from `admin_cidr`, permits Nagios HTTP only from `admin_cidr`, and permits NRPE plus ICMP host checks only from the monitor security group.

Run one command at a time and inspect the plan before applying:

```bash
terraform fmt -recursive
terraform init
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
terraform output
```

`fmt` formats HCL. `init` downloads the AWS provider and initializes the local backend. `validate` checks Terraform structure and provider arguments. `plan` previews changes and saves the exact proposal in `tfplan`. `apply` creates the resources in that saved plan. `output` prints the two IP addresses and URLs. Applying creates billable AWS resources; review the plan and account costs first.

Terraform files:

- `versions.tf` pins the Terraform minimum and AWS provider major version and selects the configured region.
- `variables.tf` declares region, admin CIDR, key name, instance size, subnet, and app disk size; descriptions explain each input.
- `main.tf` discovers the default VPC and Ubuntu AMI, defines ingress/egress security rules, and calls the same `modules/server` module twice.
- `modules/server/main.tf` creates one encrypted EBS-backed EC2 instance and requires IMDSv2. Its input variables are the instance name, AMI, size, subnet, security groups, key pair, and disk size.
- `outputs.tf` exposes addresses needed by Ansible and the browser.
- `terraform.tfvars.example` is a template only. The real `terraform.tfvars`, plans, and state are ignored by Git.

State is local for this individual demonstration. Terraform uses it to map declared resources to real AWS objects. Do not delete it while resources exist, do not commit it, and back it up securely. A team deployment should use an access-controlled remote backend with locking. Destroy demo resources when finished:

```bash
terraform destroy
```

Review the destroy plan and type `yes` only when it lists the intended project resources. This deletes the created EC2 instances and their root volumes.

## 2. Configure and Deploy with Ansible

Run these steps on the **controller**. Obtain the addresses with `terraform output`, then edit `devops/ansible/inventory/hosts.ini`: replace the `APP_PUBLIC_IP` and `MONITOR_PUBLIC_IP` SSH addresses, the corresponding `APP_PRIVATE_IP` and `MONITOR_PRIVATE_IP` Nagios/NRPE addresses, and the SSH key path. For a local VM demo use its private IP for both address fields and its SSH username instead of `ubuntu` if needed, and set `admin_cidr` in the deployment variables to the controller's reachable IP in CIDR notation.

```bash
cd /mnt/c/Users/shubh/OneDrive/Desktop/nosql2/devops/ansible
export ANSIBLE_CONFIG="$PWD/ansible.cfg"
export ANSIBLE_ROLES_PATH="$PWD/roles"
ansible-galaxy collection install -r requirements.yml
cp vars/deployment.example.yml vars/deployment.yml
nano vars/deployment.yml
```

The two `export` commands explicitly select the project config and local role directory. This is needed when running from a Windows-mounted workspace in WSL, where Ansible may ignore `ansible.cfg` because the mount is reported as world-writable.

Enter a MongoDB URI reachable from the app server and generate a long random Flask key. For MongoDB Atlas, use a database user with only the permissions the app needs, TLS, and an IP access rule restricted to the app host. `deployment.yml` is Git-ignored. Encrypt it before use:

```bash
ansible-vault encrypt vars/deployment.yml
ansible-playbook -i inventory/hosts.ini playbooks/site.yml --ask-vault-pass --syntax-check
ansible -i inventory/hosts.ini all -m ping
ansible-playbook -i inventory/hosts.ini playbooks/site.yml --ask-vault-pass
```

The collection command installs `community.general`, which provides Ansible's UFW module. The copy command creates your private variable file; edit it before encrypting. `ansible-vault encrypt` protects MongoDB credentials and the Flask key; remember the vault password yourself. The syntax check validates playbook structure. `ansible ... -m ping` checks SSH and Python access. The final playbook run performs configuration; it asks for the vault password to read encrypted values.

The single playbook applies roles in this order: `common` on both hosts; `app` and `nagios_agent` on the app host; `nagios_server` on the monitoring host. The common role installs Python, build libraries, Git, curl, rsync, and UFW, permits SSH, and enables the firewall. The app role uses rsync to copy the existing project while excluding `.git`, `.venv`, `.env`, model caches, the `devops/` source tree, and uploaded files; it then sets ownership to the service account, creates a virtual environment, installs `requirements.txt`, writes a root-owned environment file with restricted permissions, initializes MongoDB schemas/indexes, starts Gunicorn through systemd, and asserts MongoDB health. It does not install MongoDB; it connects to the URI you supply. The Nagios roles install NRPE and Nagios Core, copy canonical configs/plugins from `devops/nagios/`, validate Nagios configuration, and enable services.

Verify on the **app server**:

```bash
sudo systemctl status smartparking --no-pager
curl -i http://127.0.0.1:5000/health
sudo journalctl -u smartparking -n 50 --no-pager
```

The expected healthy endpoint response is HTTP 200 with JSON fields `application: ok`, `database: ok`, and an ISO timestamp. A database outage returns HTTP 503 and `database: unavailable`. The endpoint runs a real MongoDB ping; it does not report a hard-coded status.

## 3. Enforce Configuration with Puppet

Puppet is deliberately a **standalone apply** in this student lab. Ansible performs initial deployment; Puppet checks and corrects selected desired state on later runs. Run Puppet commands on the **app server** after Ansible has deployed the application. First copy the Puppet module from the controller to the app host using Ansible:

```bash
cd /mnt/c/Users/shubh/OneDrive/Desktop/nosql2/devops/ansible
ansible app -i inventory/hosts.ini -m file -a "path=/opt/smartparking/devops/puppet state=directory mode=0755" --become
ansible app -i inventory/hosts.ini -m copy -a "src=../puppet/ dest=/opt/smartparking/devops/puppet/" --become
```

On Ubuntu 24.04, install Puppet Agent package tools on the app server:

```bash
cd /tmp
curl -LO https://apt.puppet.com/puppet8-release-noble.deb
sudo dpkg -i puppet8-release-noble.deb
sudo apt update
sudo apt install -y puppet-agent
```

The release package registers Puppet's signed apt repository. `dpkg` installs that repository definition, then `apt` installs the Puppet Agent binaries. This demo uses `puppet apply` locally; no Puppet master or certificate signing is needed.

Preview and apply the app policy on the **app server**:

```bash
sudo /opt/puppetlabs/bin/puppet apply --modulepath=/opt/smartparking/devops/puppet/modules --noop /opt/smartparking/devops/puppet/manifests/app.pp
sudo /opt/puppetlabs/bin/puppet apply --modulepath=/opt/smartparking/devops/puppet/modules /opt/smartparking/devops/puppet/manifests/app.pp
sudo /opt/puppetlabs/bin/puppet apply --modulepath=/opt/smartparking/devops/puppet/modules /opt/smartparking/devops/puppet/manifests/nagios_agent.pp
```

`--noop` previews changes without modifying the server. `app.pp` includes the `smartparking::app` class: Puppet ensures the service account/group and app directory exist, Python is installed, the systemd unit has the expected content and permissions, systemd reloads after unit changes, and the service is enabled/running. It does not manage or print the secret environment file. `nagios_agent.pp` ensures NRPE, the health plugin, its NRPE drop-in, and the NRPE service are present. The `file`, `package`, `user`, `group`, `exec`, and `service` resources describe desired state; Puppet compares actual state to that declaration and changes only drifted resources.

Drift demonstration, on the **app server**:

```bash
sudo systemctl stop smartparking
sudo chmod 0600 /etc/systemd/system/smartparking.service
sudo /opt/puppetlabs/bin/puppet apply --modulepath=/opt/smartparking/devops/puppet/modules /opt/smartparking/devops/puppet/manifests/app.pp
sudo systemctl is-active smartparking
stat -c '%a %n' /etc/systemd/system/smartparking.service
```

Stopping the service and changing its unit permissions creates two deliberate deviations. Puppet should report corrective changes, start the service, and restore mode `644`. Only do this on the demonstration host, not a production server.

## 4. Monitor with Nagios

Ansible installs Nagios Core on the **monitor server** and NRPE on the **app server**. NRPE accepts checks only from localhost and the monitor address; the cloud security group and UFW also restrict port 5666. Nagios checks:

- Host availability with the standard host ping check.
- CPU load averages with `check_load` warning at `1.5,1.0,0.8` and critical at `3.0,2.0,1.5` for 1-, 5-, and 15-minute averages.
- Root filesystem free space with warning below 20% free and critical below 10% free.
- Available memory with the custom `check_memory.sh`: warning below 20% available and critical below 10%.
- Uptime with a warning during the first five minutes after boot.
- Flask and MongoDB connectivity using the custom Python plugin against `/health`. The database check is a real MongoDB ping made by Flask; it checks database connectivity, not a remote host's `mongod` process state.

Set an initial Nagios web password on the **monitor server**. This command prompts for the password; enter it in the server terminal and do not put it in a file or share it:

```bash
sudo htpasswd -c /etc/nagios4/htpasswd.users nagiosadmin
sudo nagios4 -v /etc/nagios4/nagios.cfg
sudo systemctl status nagios4 apache2 --no-pager
```

The first command creates the dashboard login. `nagios4 -v` validates the live configuration; the status command checks the monitoring and web services. Open `http://MONITOR_SERVER_IP/nagios4` from the allowed administrator network and sign in. HTTP is for this isolated demonstration only; use TLS and stronger access controls outside it. Nagios displays WARNING/CRITICAL state transitions. Email delivery needs a configured mail transport and recipient; this lab does not claim email has been configured.

## Demonstration Tests

Run tests only on disposable demo VMs. These are instructions and expected observations, not results from this workspace.

From the repository root, the standalone Nagios plugin tests need only Python's standard library. The Flask health-route tests require the project dependencies to be installed first:

```bash
python -m unittest discover -s tests -p "test_nagios_plugin.py" -v
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p "test_health.py" -v
```

The first command verifies the plugin's OK and CRITICAL exit codes using mocked HTTP responses. The second and third install app dependencies and then verify the Flask endpoint's healthy/degraded contract without requiring a live MongoDB instance.

| Test / objective | Command and expected observation | Verification and screenshot |
| --- | --- | --- |
| Terraform provisioning | Run `terraform plan` then `terraform apply`; expected plan shows two instances and two security groups, and apply ends with resource creation summaries. | Capture the reviewed plan, apply summary, and `terraform output` with IPs. Never include AWS keys. |
| Ansible deployment | Run the main playbook; expected recap has no failed tasks and the final health assertion succeeds. | Capture play recap, `systemctl status smartparking`, and `curl -i http://127.0.0.1:5000/health`. |
| Application failure alert | On the app host run `sudo systemctl stop smartparking`; wait for a Nagios check interval. Expected Flask and database checks become CRITICAL because the endpoint cannot be reached. Restore with `sudo systemctl start smartparking`. | Capture the Nagios service problem and recovery views, plus `systemctl is-active smartparking`. |
| MongoDB connectivity alert | Only if MongoDB is installed on the demo host, run `sudo systemctl stop mongod`, wait for the next check, then restore with `sudo systemctl start mongod`. Expected `/health` is HTTP 503 and the MongoDB service is CRITICAL. Do not stop a shared/production database. | Capture the 503 JSON and Nagios MongoDB connectivity state. For Atlas or another shared service, use a disposable test database instead. |
| Puppet drift correction | Stop the app and change the unit mode using the drift commands above, then apply Puppet. Expected service is active and unit mode is `644`. | Capture Puppet's changed-resource summary and the restored service/mode commands. |
| CPU threshold | On the app VM run `sudo apt install -y stress-ng`, then `stress-ng --cpu 2 --timeout 90s`. Expected CPU load may cross the configured warning threshold; restore occurs automatically after 90 seconds. | Capture the Nagios CPU service state during the test and after recovery. A short run may not cross the 1-minute load threshold; do not report a warning unless the UI showed one. |
| Memory and disk thresholds | Use a disposable VM. Review the current `check_memory.sh` and `check_disk` thresholds first. If safe resource pressure is not enough to cross the real thresholds, temporarily lower the warning threshold, validate/restart NRPE, and restore the original config after the screenshot. Never fill a production disk or allocate memory until a host becomes unstable. | Capture threshold values, resulting Nagios state, and the restored configuration. Record whether the threshold was actually crossed. |
| Existing parking workflow | Use the deployed dashboard to create a test vehicle/session, perform entry and exit, and verify the calculated fee and released slot. | Capture dashboard health panel and the completed session/slot status. Use test records, not personal data. |

Record your own date, commands, actual output, and screenshots in the report. An expected observation is not evidence that a test passed.

## Configuration and Security Notes

- `.env` and `devops/ansible/vars/deployment.yml` contain secrets and are ignored by Git. Encrypt the Ansible file with Ansible Vault. Never commit private keys, Terraform state/plans, or actual `terraform.tfvars`.
- Ansible installs the app's Python requirements, including ML/CV packages. That may take time and needs more disk/RAM than a minimal Flask-only service. The app VM defaults to 2 GiB RAM and 30 GiB disk; YOLO inference/training can still be resource-intensive.
- MongoDB installation is intentionally not duplicated. The app connects to the MongoDB URI supplied through Vault. For a local database, install MongoDB separately on a VM and restrict its network access.
- HTTP and direct app port 5000 are used for an isolated course demo. Production use requires HTTPS, authentication, backups, least-privilege MongoDB credentials, patched OS images, and restricted network access.
- Terraform state uses a local backend for this single-student exercise; use a secured remote backend for collaborative production environments.