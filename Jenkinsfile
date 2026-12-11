// Jenkins pipeline of CincoAudit.
//
// GitHub sends a push event to Jenkins (webhook through ngrok) after each
// commit to main. Jenkins then runs these stages:
//   1. Set up Python    makes a virtual environment and installs the libraries.
//   2. Lint             flake8 examines the code.
//   3. Unit tests       the unit tests run. They send no network requests.
//   4. Audit the device CincoAudit reads the running configuration of the
//                       IOS XE device with NETCONF and compares it with the
//                       baseline. A discrepancy sends a Webex alert and makes
//                       the build UNSTABLE.
// After each build, Jenkins sends the build result to the Webex space.
//
// Jenkins credentials (Manage Jenkins > Credentials), never in this file:
//   iosxe-netconf     Username with password of the device
//   webex-bot-token   Secret text: access token of the Webex bot
//   webex-room-id     Secret text: ID of the Webex space
//
// Feature owner: Aaron Christopher S. Ramos (branch feature/auditor-foundation).

pipeline {
    agent any

    triggers {
        githubPush()
    }

    options {
        timestamps()
        timeout(time: 20, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '30'))
    }

    parameters {
        string(name: 'NETCONF_HOST', defaultValue: 'devnetsandboxiosxec8k.cisco.com',
               description: 'Address of the IOS XE device')
        string(name: 'NETCONF_PORT', defaultValue: '830', description: 'NETCONF port')
        booleanParam(name: 'RUN_AUDIT', defaultValue: true,
                     description: 'Audit the device after the tests')
    }

    environment {
        PYTHONDONTWRITEBYTECODE = '1'
        PYTHONUNBUFFERED = '1'
    }

    stages {
        stage('Set up Python') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install --quiet --upgrade pip
                    .venv/bin/python -m pip install --quiet -r requirements.txt -r requirements-dev.txt
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '.venv/bin/python -m flake8 --count --statistics .'
            }
        }

        stage('Unit tests') {
            steps {
                sh '.venv/bin/python -m unittest -v'
            }
        }

        stage('Audit the device') {
            // audit.py comes with the last pull request (feature/audit-cli).
            // Before that merge, Jenkins skips this stage.
            when {
                expression { return params.RUN_AUDIT && fileExists('audit.py') }
            }
            steps {
                withCredentials([
                    usernamePassword(credentialsId: 'iosxe-netconf',
                                     usernameVariable: 'NETCONF_USERNAME',
                                     passwordVariable: 'NETCONF_PASSWORD'),
                    string(credentialsId: 'webex-bot-token', variable: 'WEBEX_TOKEN'),
                    string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
                ]) {
                    script {
                        // The first build of a new job has no parameter
                        // variables yet. The ':-' values are the defaults.
                        def code = sh(returnStatus: true, script:
                            '.venv/bin/python audit.py --host "${NETCONF_HOST:-devnetsandboxiosxec8k.cisco.com}" --port "${NETCONF_PORT:-830}" --no-color --notify')
                        if (code == 1) {
                            unstable('The device has configuration discrepancies. Webex alert sent.')
                        } else if (code != 0) {
                            error("The audit stopped with exit code ${code}.")
                        }
                    }
                }
            }
        }
    }

    post {
        always {
            script {
                if (fileExists('.venv/bin/python') && fileExists('audit.py')) {
                    withCredentials([
                        string(credentialsId: 'webex-bot-token', variable: 'WEBEX_TOKEN'),
                        string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
                    ]) {
                        withEnv(["BUILD_RESULT=${currentBuild.currentResult}"]) {
                            sh '.venv/bin/python audit.py --build-status "$BUILD_RESULT" --build-name "$JOB_NAME #$BUILD_NUMBER" --build-url "$BUILD_URL" || true'
                        }
                    }
                }
            }
        }
    }
}
