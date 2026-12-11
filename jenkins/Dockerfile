# Jenkins server image for CincoAudit.
#
# The official Jenkins image has no Python. This image adds Python 3 and the
# venv module, which the Jenkinsfile uses.
#
# Build:  docker build --tag cincoaudit-jenkins jenkins
# Run:    docker run --detach --name jenkins --publish 8080:8080 --volume jenkins_home:/var/jenkins_home --restart unless-stopped cincoaudit-jenkins
#
# Feature owner: Aaron Christopher S. Ramos (branch feature/auditor-foundation).

FROM jenkins/jenkins:lts-jdk21

USER root
RUN apt-get update \
    && apt-get install --yes --no-install-recommends python3 python3-venv python3-pip \
    && rm -rf /var/lib/apt/lists/*

USER jenkins
