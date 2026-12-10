pipeline {
    agent any

    triggers { githubPush() }          // fired by the GitHub webhook

    environment {
        COMPOSE_FILE = 'docker-compose.jenkins.yml'
        APP_NETWORK  = 'tripgenie-ci_default'   // compose project "tripgenie-ci" + "_default"
        TESTS_REPO   = 'https://github.com/Nazir-Ahmed72/tripgenie-selenium-tests.git'
        TEST_IMAGE   = 'tripgenie-selenium-tests:latest'
    }

    stages {
        stage('Checkout App') {
            steps {
                git branch: 'main', url: 'https://github.com/Nazir-Ahmed72/tripGenie2.0.git'
                script {
                    // Email of the person who made the push (from the commit, not hard-coded)
                    env.COMMIT_EMAIL = sh(script: 'git log -1 --pretty=format:%ae', returnStdout: true).trim()
                    env.COMMIT_AUTHOR = sh(script: 'git log -1 --pretty=format:%an', returnStdout: true).trim()
                    echo "Triggered by: ${env.COMMIT_AUTHOR} <${env.COMMIT_EMAIL}>"
                }
            }
        }

        stage('Pull base images') {
            steps {
                script {
                    ['postgres:16-alpine', 'node:20-alpine', 'python:3.11-slim', 'nginx:alpine'].each {
                        docker.image(it).pull()
                    }
                }
            }
        }

        stage('Build & Deploy') {
            steps {
                withCredentials([file(credentialsId: 'tripgenie-env', variable: 'ENV_FILE')]) {
                    sh '''
                        rm -f .env
                        cp "$ENV_FILE" .env && chmod 600 .env
                        docker compose -f $COMPOSE_FILE down --remove-orphans
                        docker compose -f $COMPOSE_FILE up -d
                    '''
                }
            }
        }

        stage('Health check') {
            steps {
                sh '''
                    for i in $(seq 1 30); do
                        if curl -sf http://localhost:4000 > /dev/null && curl -sf http://localhost:6001/health; then
                            echo "App is up"; exit 0
                        fi
                        sleep 5
                    done
                    docker compose -f $COMPOSE_FILE logs --tail=50
                    exit 1
                '''
            }
        }

        stage('Checkout Tests') {
            steps {
                dir('selenium-tests') {
                    git branch: 'main', url: "${TESTS_REPO}"
                }
            }
        }

        stage('Build Test Image') {
            steps {
                sh 'docker build -t $TEST_IMAGE selenium-tests'
            }
        }

        stage('Run Selenium Tests (Docker, headless Chrome)') {
            steps {
                sh 'rm -rf test-results && mkdir -p test-results'
                script {
                    // Run tests in a container on the same Docker network as the app
                    def rc = sh(returnStatus: true, script: '''
                        docker run --rm \
                          --network $APP_NETWORK \
                          --shm-size=2g \
                          -u $(id -u):$(id -g) \
                          -e BASE_URL=http://ci-frontend \
                          -v "$WORKSPACE/test-results:/tests/test-results" \
                          $TEST_IMAGE
                    ''')
                    echo "pytest exit code: ${rc}"
                }
            }
            post {
                always {
                    script {
                        def r = junit allowEmptyResults: true, testResults: 'test-results/results.xml'
                        env.TEST_SUMMARY = "Total: ${r.totalCount}, Passed: ${r.passCount}, Failed: ${r.failCount}, Skipped: ${r.skipCount}"
                    }
                }
            }
        }
    }

    post {
        always {
            emailext(
                to: "${env.COMMIT_EMAIL}",
                subject: "TripGenie build #${env.BUILD_NUMBER} - ${currentBuild.currentResult} - Selenium test results",
                body: """Hello ${env.COMMIT_AUTHOR},

Your push to TripGenie triggered Jenkins build #${env.BUILD_NUMBER}.

Build result : ${currentBuild.currentResult}
Test results : ${env.TEST_SUMMARY ?: 'Tests did not run'}

App URL      : http://51.21.23.233:4000
Test report  : ${env.BUILD_URL}testReport/
Console      : ${env.BUILD_URL}console

The JUnit XML report is attached.
""",
                attachmentsPattern: 'test-results/results.xml',
                attachLog: true
            )
        }
    }
}
