# CincoIP backlog

This list contains the enhancements that the team did not include in version 1.1.0. The "Completed" table shows the items of version 1.1.0 (Project Activity 4).

The priority shows the value for a network technician. The size is a team estimate: S = less than 2 hours, M = 2 to 6 hours, L = more than 6 hours.

| ID | Enhancement | Value | Priority | Size |
|---|---|---|---|---|
| B-05 | Interactive menu. Show a menu when the user starts the application without options. | New users do not have to learn the options. | Medium | M |
| B-06 | Cache. Keep the result of a lookup for a short time. | The application uses less of the API quota. | Medium | M |
| B-07 | Monitor mode. Examine the public address at an interval and tell the user when the address changes. | The technician finds a change of a dynamic address. | Medium | M |
| B-09 | API key support. Read an optional key from an environment variable for paid API plans. | The application gets a larger quota. | Low | S |
| B-11 | Subnet calculator. Show the network address, the broadcast address, and the host range for an address and a prefix. | The technician uses one tool for more tasks. | Low | M |
| B-12 | Web interface (Flask). | Users without a terminal can use the application. | Low | L |

## Completed

Team Cinco De Mayo completed these items in Project Activity 4 (version 1.1.0).

| ID | Enhancement | Version | Owner | Branch |
|---|---|---|---|---|
| B-01 | Automatic test run on each pull request (GitHub Actions). | 1.1.0 | Aaron Christopher S. Ramos | `feature/ci-pipeline` |
| B-02 | Local addresses and NAT detection. Show the private IPv4 and IPv6 addresses of the computer and compare them with the public addresses. | 1.1.0 | Shean Terrence M. Bondoc | `feature/nat-detection` |
| B-03 | Bulk lookup. Read a list of addresses from a file (`--file addresses.txt`). | 1.1.0 | Arnold Janssen S. Martinez | `feature/bulk-lookup` |
| B-04 | Reverse DNS. Show the host name (PTR record) of each address. | 1.1.0 | Martin Raymund C. Piñol | `feature/reverse-dns` |
| B-08 | Container image (Docker). | 1.1.0 | Aaron Christopher S. Ramos | `feature/ci-pipeline` |
| B-10 | Map link. Show an OpenStreetMap link for the coordinates. | 1.1.0 | Kristian Yuji M. Bagdoc | `feature/map-link` |

## Rules for the backlog

1. Add a new item at the end of the table with the next ID.
2. Do not delete a completed item. Move it to a "Completed" table with the version number.
3. Make one branch and one pull request for each item.

# CincoAudit backlog

CincoAudit is the network configuration auditor of the Alternative Assessment (Final Exam Equivalent). The IDs start with `A-`. The size uses the same scale as the CincoIP backlog.

| ID | Enhancement | Value | Priority | Size |
|---|---|---|---|---|
| A-06 | Device inventory. Audit a list of devices from a file in one run. | One run examines a full site. | High | M |
| A-07 | Remediation with rollback. Send the correct values with `<edit-config>` to the candidate datastore, and use a confirmed commit so that the device goes back to the old configuration on an error. | The tool corrects a discrepancy and does not only report it. | High | L |
| A-08 | SSH host key check. Keep the host keys of the devices and reject an unknown key. | Prevents a connection to a false device. | High | S |
| A-09 | Scheduled audit. A Jenkins `cron` trigger runs the audit each day, also without a commit. | The team finds a configuration drift on the same day. | Medium | S |
| A-10 | OpenConfig and RESTCONF. Read the configuration with the OpenConfig models or with RESTCONF. | The tool supports devices of other vendors. | Medium | L |
| A-11 | Webex bot commands. The L1 engineer sends "audit" in the space, and the bot runs the audit. | The engineer starts an audit without a terminal. | Low | M |

## Completed (CincoAudit 1.0.0)

| ID | Enhancement | Owner | Branch |
|---|---|---|---|
| A-01 | Repository foundation: package, Jenkinsfile, Jenkins image with Python, layout guard update, sample configurations. | Aaron Christopher S. Ramos | `feature/auditor-foundation` |
| A-02 | NETCONF client: read the running configuration with `<get-config>`. | Martin Raymund C. Piñol | `feature/netconf-client` |
| A-03 | YANG baseline and comparison engine (8 rules, 7 check types). | Shean Terrence M. Bondoc | `feature/config-compare` |
| A-04 | Webex Teams alerts and Jenkins build messages. | Kristian Yuji M. Bagdoc | `feature/webex-alert` |
| A-05 | Terminal report and JSON output. | Arnold Janssen S. Martinez | `feature/audit-report` |
| A-12 | Command-line integration, `.env` settings, README, and this backlog. | Aaron Christopher S. Ramos | `feature/audit-cli` |
