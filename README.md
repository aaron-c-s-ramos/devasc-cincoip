# devasc-cincoip

[![CI/CD](https://github.com/aaron-c-s-ramos/devasc-cincoip/actions/workflows/ci.yml/badge.svg)](https://github.com/aaron-c-s-ramos/devasc-cincoip/actions/workflows/ci.yml)

This repository holds the two applications of team Cinco De Mayo (DEVASC, IT26210, UST 4ITB):

| Application | Purpose | Activity |
|---|---|---|
| **CincoAudit** (`audit.py`, `netaudit/`) | Automated network configuration auditor: NETCONF, YANG, Webex Teams, Jenkins | Alternative Assessment (Final Exam Equivalent) |
| **CincoIP** (`main.py`, `cincoip/`) | Public IPv4 and IPv6 address information | Project Activities 3 and 4 |

## CincoAudit - Automated Network Configuration Auditor

CincoAudit is a Python command-line tool for Level 1 (L1) Support Engineers. It reads the running configuration of a Cisco IOS XE device with NETCONF. It compares the configuration with a team standard that uses paths of the `Cisco-IOS-XE-native` YANG data model. When it finds a discrepancy, it sends an alert to a Webex space through the Webex REST API over HTTPS. Jenkins runs the unit tests and the audit after each commit to `main`.

### How CincoAudit operates

```
GitHub (push to main) --webhook--> ngrok --> Jenkins
                                              |  1. Set up Python
                                              |  2. Lint (flake8)
                                              |  3. Unit tests (215 tests)
                                              |  4. Audit the device
                                              v
       IOS XE device <--NETCONF get-config (SSH, port 830)-- audit.py
                                              |
              baselines/ios_xe_standard.json  |  compare.py: 8 YANG path rules
                                              v
       Webex space "Cinco De Mayo L1 Support" <--HTTPS POST /v1/messages-- webex.py
```

### Features

| No. | Feature | Module | Owner |
|---|---|---|---|
| 1 | Connects to the device with NETCONF over SSH (port 830), makes sure that the NETCONF hello names the `Cisco-IOS-XE-native` module or the YANG library capability, and reads the running configuration with `<get-config>` and a subtree filter. | `netaudit/netconf_client.py` | Martin Raymund C. Piñol |
| 2 | Compares the configuration with 8 rules. Each rule gives a YANG path, a check type, and the expected value. | `netaudit/compare.py`, `netaudit/baselines/ios_xe_standard.json` | Shean Terrence M. Bondoc |
| 3 | Sends a Markdown alert with each discrepancy to the Webex space. Sends the result of each Jenkins build. Lists the spaces of the bot. | `netaudit/webex.py` | Kristian Yuji M. Bagdoc |
| 4 | Prints the results as a table with colors, or as JSON. | `netaudit/report.py` | Arnold Janssen S. Martinez |
| 5 | Command-line options, `.env` settings, exit codes, and the Jenkins pipeline. | `netaudit/cli.py`, `audit.py`, `Jenkinsfile`, `jenkins/Dockerfile` | Aaron Christopher S. Ramos |

### The baseline (team standard)

| ID | Check | YANG path (`/ios:native/...`) | Expected |
|---|---|---|---|
| R01 | Host name obeys the naming standard | `ios:hostname` | matches `CDM-[A-Z0-9-]+` |
| R02 | Domain name is set | `ios:ip/ios:domain/ios:name` | `cincodemayo.lab` |
| R03 | MOTD banner warns unauthorized users | `ios:banner/ios:motd/ios:banner` | contains `Authorized access only` |
| R04 | Service password-encryption is on | `ios:service/ios:password-encryption` | configured |
| R05 | HTTP server (port 80) is off | `ios:ip/ios-http:http/ios-http:server` | `false` |
| R06 | NTP server is time.google.com | `ios:ntp/ios-ntp:server/ios-ntp:server-list/ios-ntp:ip-address` | includes `216.239.35.0` |
| R07 | Syslog server is set | `ios:logging/ios:host/ios:ipv4-host-list/ios:ipv4-host` | configured |
| R08 | Each GigabitEthernet port has a description | `ios:interface/ios:GigabitEthernet` | `description` on each item |

To change the standard, edit `netaudit/baselines/ios_xe_standard.json`. Check types: `equals`, `pattern`, `contains`, `includes`, `present`, `absent`, `each_has`.

### Installation

```
git clone https://github.com/aaron-c-s-ramos/devasc-cincoip.git
cd devasc-cincoip
python -m pip install -r requirements.txt
copy .env.example .env
```

On Linux and macOS, use `cp .env.example .env` and `python3`. Write the device and Webex values in `.env`. Git ignores `.env`. Never commit it.

| Variable | Value |
|---|---|
| `NETCONF_HOST` | Address of the IOS XE device. The DevNet Always-On sandbox page gives the current address. |
| `NETCONF_PORT` | `830` |
| `NETCONF_USERNAME`, `NETCONF_PASSWORD` | Device credentials from the sandbox page |
| `WEBEX_TOKEN` | Access token of the Webex bot |
| `WEBEX_ROOM_ID` | ID of the Webex space (`python audit.py --list-rooms` shows it) |

### Usage

```
python audit.py [-h] [--host HOST] [--port PORT] [--xml-file FILE] [--baseline FILE] [--show-config] [--save-xml FILE] [--json] [--no-color] [--notify] [--list-rooms] [--build-status STATUS] [--build-name BUILD_NAME] [--build-url BUILD_URL] [--version]
```

| Command | Result |
|---|---|
| `python audit.py` | Audits the device in `.env` and prints the report. |
| `python audit.py --show-config` | Prints the running configuration XML first. |
| `python audit.py --notify` | Sends a Webex alert when the device has a discrepancy. |
| `python audit.py --xml-file tests/fixtures/running_config_sample.xml` | Audits a saved file (no device necessary). |
| `python audit.py --json` | Prints the report as JSON. |
| `python audit.py --list-rooms` | Lists the Webex spaces of the bot and their IDs. |
| `python audit.py --build-status SUCCESS --build-name "CincoAudit #12" --build-url URL` | Sends a Jenkins build result to the Webex space, then stops. The `Jenkinsfile` uses this command after each build. |

Exit codes: `0` = compliant, `1` = discrepancies found, `2` = error.

### Sample output

Command: `python audit.py --xml-file tests/fixtures/running_config_sample.xml --no-color` (sample data)

```
CincoAudit 1.0.0 - baseline: Cinco De Mayo IOS XE configuration standard
Configuration audit of tests/fixtures/running_config_sample.xml
+-----+--------+----------------------------------------------+--------------------------+--------------------------+
| ID  | Status | Check                                        | Expected                 | Actual                   |
+-----+--------+----------------------------------------------+--------------------------+--------------------------+
| R01 | FAIL   | Host name obeys the naming standard          | CDM-[A-Z0-9-]+           | Cat8kv-AlwaysOn          |
| R02 | FAIL   | Domain name is set                           | cincodemayo.lab          | cisco.com                |
| R03 | FAIL   | MOTD banner warns unauthorized users         | Authorized access only   | Welcome to the DevNet... |
| R04 | FAIL   | Service password-encryption is on            | configured               | -                        |
| R05 | FAIL   | HTTP server (port 80) is off                 | false                    | true                     |
| R06 | FAIL   | NTP server is time.google.com                | 216.239.35.0             | -                        |
| R07 | FAIL   | Syslog server is set                         | configured               | -                        |
| R08 | FAIL   | Each GigabitEthernet port has a description  | description on each item | missing on GigabitEth... |
+-----+--------+----------------------------------------------+--------------------------+--------------------------+
Result: 8 checks, 0 passed, 8 failed.
```

### Jenkins pipeline

The `Jenkinsfile` has four stages: Set up Python, Lint, Unit tests, and Audit the device. A discrepancy makes the build UNSTABLE and sends a Webex alert. After each build, Jenkins sends the build result to the Webex space. Jenkins keeps the device credentials and the Webex values as credentials (`iosxe-netconf`, `webex-bot-token`, `webex-room-id`), not in the repository.

Run Jenkins with Python in Docker:

```
docker build --tag cincoaudit-jenkins jenkins
docker run --detach --name jenkins --publish 8080:8080 --volume jenkins_home:/var/jenkins_home --restart unless-stopped cincoaudit-jenkins
```

GitHub Actions (`.github/workflows/ci.yml`) still examines each pull request. Branch protection on `main` requires its "CI passed" check and one approval.

### Limitations

- CincoAudit reads the configuration. It does not change the device.
- It supports Cisco IOS XE with the `Cisco-IOS-XE-native` model only.
- It accepts an unknown SSH host key (`hostkey_verify=False`). This setting is permitted in a lab only.
- It audits one device in each run.

## CincoIP (Project Activities 3 and 4)

CincoIP is a Python command-line application for network technicians. It shows the public IPv4 address and the public IPv6 address of the computer. For each address, it also shows the location, the internet service provider (ISP), the autonomous system number (ASN), and the country code.

Team Cinco De Mayo made this application for DEVASC Project Activity 3 (Social Coding), Option 2: New Code - Create an IPv4/IPv6 Address Application. Version 1.1.0 is the result of DEVASC Project Activity 4 (Automated Software Testing and Deployment). It adds four backlog features and a CI/CD pipeline with GitHub Actions.

### Features

| No. | Feature | Module |
|---|---|---|
| 1 | Shows the public IPv4 address of the computer. | `cincoip/api_client.py` |
| 2 | Shows the public IPv6 address of the computer. If the network has no IPv6 connection, the application gives a clear message and continues. | `cincoip/api_client.py` |
| 3 | Shows the city, region, country, country code, coordinates, time zone, ISP, organization, and ASN of each public address. A second API is the fallback if the first API fails. | `cincoip/geo.py` |
| 4 | Looks up an address that the user gives (`--ip`). The application examines the address before it sends a request. It does not send private addresses to an external API. | `cincoip/validators.py` |
| 5 | Prints an aligned table with colors. The colors go off automatically when the output goes to a file. | `cincoip/formatter.py` |
| 6 | Prints the report as JSON (`--json`) for use by other programs. | `cincoip/formatter.py` |
| 7 | Saves the report to a text file, a JSON file, or a CSV file (`--save`). | `cincoip/exporter.py` |
| 8 | Has 124 unit tests that send no network requests. | `tests/` |
| 9 | Shows the local address of the computer and the NAT status (`--local`). New in 1.1.0. | `cincoip/local_net.py` |
| 10 | Shows the host name of each address from its PTR record (`--rdns`). New in 1.1.0. | `cincoip/rdns.py` |
| 11 | Looks up all the addresses in a text file (`--file`). New in 1.1.0. | `cincoip/bulk.py` |
| 12 | Shows an OpenStreetMap link for the location. New in 1.1.0. | `cincoip/formatter.py` |
| 13 | GitHub Actions does the tests on each commit, and publishes a container image after each merge to `main`. New in 1.1.0. | `.github/workflows/ci.yml`, `Dockerfile` |

### Requirements

- Python 3.10 or later. The CI/CD pipeline does the tests on Python 3.10, 3.12, and 3.13 on Ubuntu, and on Python 3.13 on Windows.
- The `requests` library. The `requirements.txt` file also installs `ncclient`, which only CincoAudit uses.
- An internet connection.
- No API key is necessary.

### Installation

1. Clone the repository.

   ```
   git clone https://github.com/aaron-c-s-ramos/devasc-cincoip.git
   cd devasc-cincoip
   ```

2. Install the libraries.

   ```
   python -m pip install -r requirements.txt
   ```

On Linux and macOS, use `python3` if the `python` command is not available.

### Usage

```
python main.py [-h] [-4 | -6] [--ip ADDRESS] [--file FILE] [--rdns] [--local] [--no-geo] [--json] [--no-color] [--save FILE] [--version]
```

| Option | Function |
|---|---|
| no option | Shows the public IPv4 and IPv6 addresses of the computer with all data. |
| `-4`, `--ipv4-only` | Shows only the public IPv4 address. |
| `-6`, `--ipv6-only` | Shows only the public IPv6 address. |
| `--ip ADDRESS` | Looks up the address that you give. You can use this option more than one time. |
| `--file FILE` | Looks up all the addresses in the file. Write one address on each line. Text after `#` is a comment. Maximum: 100 addresses. |
| `--rdns` | Shows the host name of each address (reverse DNS, PTR record). |
| `--local` | Shows the local address of the computer and the NAT status. Only for the addresses of the computer. |
| `--no-geo` | Shows only the addresses. The application sends no location requests. |
| `--json` | Prints the report as JSON. |
| `--no-color` | Prints the table without colors. |
| `--save FILE` | Saves the report. The extension sets the format: `.json`, `.csv`, or text for all other extensions. |
| `--version` | Shows the version of the application. |
| `-h`, `--help` | Shows the help text. |

Examples:

```
python main.py
python main.py -4
python main.py --ip 8.8.8.8 --ip 2001:4860:4860::8888
python main.py --json --save report.json
python main.py --save report.csv
python main.py --local
python main.py --ip 8.8.8.8 --rdns
python main.py --file addresses.txt --save report.csv
```

Example of an address file:

```
# Branch office routers
8.8.8.8
1.1.1.1, 9.9.9.9
2001:4860:4860::8888   # Google DNS (IPv6)
```

Exit codes: `0` = the report contains a minimum of one address. `1` = the report contains no address, the address file was not read, or the save failed. `2` = the options are not correct.

### Run with Docker

The CI/CD pipeline publishes a container image to the GitHub Container Registry after each merge to `main` and after each version tag.

```
docker pull ghcr.io/aaron-c-s-ramos/devasc-cincoip:latest
docker run --rm ghcr.io/aaron-c-s-ramos/devasc-cincoip:latest --ip 8.8.8.8 --rdns
```

To look up the addresses in a file, mount the folder of the file:

```
docker run --rm -v "$PWD:/data" ghcr.io/aaron-c-s-ramos/devasc-cincoip:latest --file /data/addresses.txt
```

The image tags: `latest` and `1.1.0` (the last version tag), `main` (the last merge to `main`), and `sha-<commit>` (each published commit).

### Sample output

Command: `python main.py --ip 8.8.8.8 --rdns`

```
CincoIP 1.1.0 - IP address report
Generated: 2026-11-29 14:05:12 (local time)

+---------------------------------------------------------------------------+
| Lookup: 8.8.8.8                                                           |
+--------------+------------------------------------------------------------+
| Address      | 8.8.8.8                                                    |
| IP version   | IPv4                                                       |
| Address type | Public                                                     |
| Host name    | dns.google                                                 |
| City         | San Jose                                                   |
| Region       | California                                                 |
| Country      | United States (US)                                         |
| Coordinates  | 37.3393939, -121.8949553                                   |
| Time zone    | America/Los_Angeles (UTC -08:00)                           |
| ISP          | Google LLC                                                 |
| Organization | Google LLC                                                 |
| ASN          | AS15169                                                    |
| Data source  | ipwho.is                                                   |
| Map          | https://www.openstreetmap.org/?mlat=37.3394&mlon=-121.8950 |
+--------------+------------------------------------------------------------+
```

The table does not divide the map link into lines. Thus the user can copy the full link.

On a network that has no IPv6 connection, `python main.py` shows this table for IPv6:

```
+-----------------------------------------------------+
| Public IPv6                                         |
+--------+--------------------------------------------+
| Status | IPv6 is not available on this network (the |
|        | connection to the server failed)           |
+--------+--------------------------------------------+
```

### Structure of the project

```
devasc-cincoip/
├── main.py              Start file of CincoIP. Run this file.
├── audit.py             Start file of CincoAudit.
├── requirements.txt     The necessary libraries (requests, ncclient).
├── requirements-dev.txt Tools for the tests and the pipeline (coverage, flake8).
├── Dockerfile           Instructions to build the CincoIP container image.
├── .dockerignore        Files that the container image does not need.
├── Jenkinsfile          The Jenkins pipeline of CincoAudit.
├── .env.example         Template of the CincoAudit settings (.env).
├── .flake8              Settings of flake8.
├── .gitignore           Files that Git does not track (for example .env).
├── README.md            This document.
├── .github/
│   └── workflows/
│       └── ci.yml       The CI/CD pipeline (GitHub Actions).
├── jenkins/
│   └── Dockerfile       Jenkins server image with Python.
├── netaudit/            The CincoAudit package.
│   ├── __init__.py      Name and version of CincoAudit.
│   ├── netconf_client.py NETCONF connection and get-config.
│   ├── compare.py       Comparison with the YANG baseline.
│   ├── webex.py         Webex alerts and build messages.
│   ├── report.py        Table output and JSON output.
│   ├── cli.py           Command-line options and the sequence of the audit.
│   └── baselines/
│       └── ios_xe_standard.json  The team standard (8 rules).
├── cincoip/             The application package.
│   ├── __init__.py      Name and version of the application.
│   ├── api_client.py    HTTP requests and the public address lookup.
│   ├── validators.py    Address validation and address categories.
│   ├── geo.py           Location, ISP, and ASN lookup with fallback.
│   ├── formatter.py     Table output, colors, and JSON output.
│   ├── exporter.py      Save to text, JSON, or CSV.
│   ├── local_net.py     Local address and NAT detection.
│   ├── rdns.py          Reverse DNS (host name) lookup.
│   ├── bulk.py          Address list from a file.
│   └── cli.py           Command-line options and the sequence of the program.
├── tests/               One test file for each module.
│   └── fixtures/        Saved running configurations for the CincoAudit tests.
└── docs/
    └── BACKLOG.md       Enhancements for a future revision.
```

| Module | Feature owner | Branch |
|---|---|---|
| `api_client.py` | Aaron Christopher S. Ramos | `feature/ip-lookup` |
| `geo.py` | Martin Raymund C. Piñol | `feature/geo-lookup` |
| `validators.py` | Shean Terrence M. Bondoc | `feature/validators` |
| `formatter.py` | Kristian Yuji M. Bagdoc | `feature/formatter` |
| `exporter.py`, `README.md`, `docs/BACKLOG.md` | Arnold Janssen S. Martinez | `feature/export-docs` |
| `cli.py`, `main.py` | Aaron Christopher S. Ramos | `feature/cli-integration` |
| `.github/workflows/ci.yml`, `Dockerfile` | Aaron Christopher S. Ramos | `feature/ci-pipeline` |
| `local_net.py` | Shean Terrence M. Bondoc | `feature/nat-detection` |
| `rdns.py` | Martin Raymund C. Piñol | `feature/reverse-dns` |
| `bulk.py`, CSV columns in `exporter.py` | Arnold Janssen S. Martinez | `feature/bulk-lookup` |
| Map link and new rows in `formatter.py` | Kristian Yuji M. Bagdoc | `feature/map-link` |
| Options of 1.1.0 in `cli.py`, this README, `docs/BACKLOG.md` | Aaron Christopher S. Ramos, Arnold Janssen S. Martinez | `feature/release-1.1` |

### How the application operates

1. `main.py` calls `cli.main()`.
2. `cli.py` reads the options with `argparse`.
3. If the user gives `--file`, `bulk.read_addresses()` reads the addresses from the file. If the user gives `--ip` or `--file`, the application uses those addresses and not the addresses of the computer.
4. `api_client.fetch_public_ip()` sends a request to the ipify API for each IP version. The ipify API replies with the address that it sees.
5. `validators.classify_ip()` gives the category of each address (for example public or private).
6. If the user gives `--rdns`, `rdns.lookup()` gets the host name of each address.
7. `geo.lookup()` sends each public address to a location API. If the first API fails, the function tries the second API.
8. If the user gives `--local`, `local_net.check()` finds the local address and compares it with the public address.
9. `cli.make_record()` puts the data of each address into one dictionary (the record).
10. `formatter.py` changes the records into a table or into JSON. `cli.py` prints the result.
11. If the user gives `--save`, `exporter.save_report()` writes the file.

#### The record

All the modules use the same dictionary for one address:

| Key | Content |
|---|---|
| `label` | Title of the table, for example `Public IPv4`. |
| `address` | The IP address as text, or `None`. |
| `version` | `4`, `6`, or `None`. |
| `category` | `public`, `private`, `loopback`, `link-local`, `multicast`, `shared (CGNAT)`, `reserved`, or `unspecified`. |
| `error` | The cause when there is no address, or `None`. |
| `geo` | The location dictionary, or `None`. Its keys are in `geo.GEO_KEYS`, plus `source`. |
| `geo_error` | The cause when there is no location data, or `None`. |
| `hostname` | Only with `--rdns`. The host name, or `None`. |
| `hostname_error` | Only with `--rdns`. The cause when there is no host name, or `None`. |
| `local_address` | Only with `--local`. The local address of the computer, or `None`. |
| `nat_status` | Only with `--local`. The NAT status as text. |

### The APIs

No API in this table uses an API key on its free endpoint.

| API | Use in CincoIP | Endpoint | Note from the API documentation |
|---|---|---|---|
| [ipify](https://www.ipify.org/) | Public IPv4 address | `https://api.ipify.org?format=json` | Replies with `{"ip": "..."}`. |
| [ipify](https://www.ipify.org/) | Public IPv6 address | `https://api6.ipify.org?format=json` | For IPv6 requests only. The request fails if the computer has no IPv6 address. |
| [ipwho.is](https://ipwhois.io/documentation) | Location, ISP, ASN (first API) | `https://ipwho.is/{address}` | Free limit: 1,000 requests each day for each client IP address. HTTP status 429 when the limit is exceeded. |
| [ipapi.co](https://ipapi.co/api/) | Location, ISP, ASN (fallback API) | `https://ipapi.co/{address}/json/` | HTTP status 429 with the reason `RateLimited` when the quota is exceeded. The documentation page does not give the free limit. |

### Tests

Run all the tests from the top folder of the project:

```
python -m unittest -v
```

The command runs all 215 tests: 124 tests of CincoIP and 91 tests of CincoAudit. The tests use `unittest.mock` to replace the API replies, the DNS replies, the sockets, the NETCONF sessions, and the Webex requests. Thus the tests operate without an internet connection or a device, and they do not use the API quota. Each module of CincoIP has one test file with the same name (`cincoip/geo.py` and `tests/test_geo.py`).

Run the same checks as the CI/CD pipeline:

```
python -m pip install -r requirements-dev.txt
python -m flake8 .
python -m coverage run -m unittest
python -m coverage report --fail-under=90
```

### CI/CD pipeline

GitHub Actions runs the workflow `.github/workflows/ci.yml` on each push to each branch, on each pull request to `main`, and on each version tag. You can also start it manually from the Actions tab.

| Job | What it does | When it runs |
|---|---|---|
| Lint (flake8) | Fails if a tracked file is outside the permitted folders and root files. Then examines the code for errors and style. | Each run |
| Test | Runs the 215 unit tests of CincoIP and CincoAudit with coverage on Ubuntu (Python 3.10, 3.12, 3.13) and Windows (Python 3.13). The coverage must be 90% or more. | Each run |
| Container build and smoke test | Builds the Docker image and runs it two times. | Each run |
| CI passed | Fails if one of the jobs before it fails. Branch protection requires this check. | Each run |
| Deploy image to GHCR | Publishes the image to `ghcr.io`. On a version tag, it publishes only if the tag matches the CincoIP version, and it also makes a GitHub release. | Only after a push to `main` or a `v*` tag, and only if "CI passed" passes |

Branch protection on `main` requires a pull request, one approval, and the "CI passed" check. Thus a change that breaks a test cannot go into `main`.

### Known limits

- The location of an IP address is an estimate. It usually shows the city of the ISP equipment, not the address of the user.
- If the computer uses a VPN or a proxy, the application shows the address of the VPN or the proxy.
- Many Philippine networks have no IPv6 connection. On those networks, the IPv6 table shows the status message.
- A large number of users behind one shared address (for example on a campus network) can use the daily quota of a free API. The fallback API decreases this risk.

### How to continue the project

**Add a location API.** Refer to the instructions at the top of `cincoip/geo.py`. Write one function that returns the keys in `GEO_KEYS`, then add it to `PROVIDERS`.

**Add an output format.** Add a function to `cincoip/formatter.py` that accepts the list of records. Then add the extension to `detect_format()` and `save_report()` in `cincoip/exporter.py`.

**Add a command-line option.** Add the option in `build_parser()` in `cincoip/cli.py`. Then use the value in `main()`.

**Add a row to the table.** Add a tuple to `record_rows()` in `cincoip/formatter.py`.

For each change, add a test to the applicable file in `tests/`.

### Git workflow

1. The `main` branch always contains code that operates. Do not commit directly to `main`.
2. Make one branch for each feature: `git checkout -b feature/<name>`.
3. Commit small changes with clear messages.
4. Push the branch and open a pull request on GitHub.
5. GitHub Actions runs the CI/CD pipeline automatically. Wait for the "CI passed" check.
6. A different team member reviews the pull request.
7. If a check fails, open the failed job in the Actions tab and find the failed test. Fix the code, and push again to the same branch.
8. After the "CI passed" check and the approval, merge the pull request and delete the branch.
9. To release a version, push a tag (for example `git tag v1.1.0` and `git push origin v1.1.0`). The pipeline then publishes the image and makes the release.

### Backlog

Refer to [docs/BACKLOG.md](docs/BACKLOG.md) for the list of enhancements for a future revision.

### Team Cinco De Mayo

| Member | Role |
|---|---|
| Martin Raymund C. Piñol | Scrum Leader, developer |
| Kristian Yuji M. Bagdoc | Recorder, developer |
| Aaron Christopher S. Ramos | Technical Lead, Repository Maintainer, and DevOps Lead (CI/CD pipeline), developer |
| Shean Terrence M. Bondoc | QA Tester and test gate owner, developer |
| Arnold Janssen S. Martinez | Documentation Lead, developer |

DEVASC, section 4ITB, University of Santo Tomas.