pipeline {
    agent any

    environment {
        APP_NAME = "personal-diary-app"
        CONTAINER_NAME = "personal-diary-container"
        PORT = "5000"
    }

    stages {
        stage('Checkout') {
            steps {
                echo '=== Stage 1: Checking out source code from Git ==='
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                echo '=== Stage 2: Installing Python dependencies ==='
                // Use sh for Linux/macOS Jenkins runners or bat for Windows Jenkins runners
                script {
                    if (isUnix()) {
                        sh 'python3 -m pip install --upgrade pip'
                        sh 'pip install -r requirements.txt'
                    } else {
                        bat 'python -m pip install --upgrade pip'
                        bat 'pip install -r requirements.txt'
                    }
                }
            }
        }

        stage('Test') {
            steps {
                echo '=== Stage 3: Running Automated Pytest Suite ==='
                script {
                    if (isUnix()) {
                        sh 'pytest --junitxml=test-results.xml'
                    } else {
                        bat 'pytest --junitxml=test-results.xml'
                    }
                }
            }
            post {
                always {
                    // Archive test results in Jenkins UI
                    junit testResults: 'test-results.xml', allowEmptyResults: true
                }
            }
        }

        stage('Build') {
            steps {
                echo '=== Stage 4: Building Docker Image ==='
                script {
                    if (isUnix()) {
                        sh "docker build -t ${APP_NAME}:${BUILD_NUMBER} -t ${APP_NAME}:latest ."
                    } else {
                        bat "docker build -t ${APP_NAME}:%BUILD_NUMBER% -t ${APP_NAME}:latest ."
                    }
                }
            }
        }

        stage('Deploy') {
            steps {
                echo '=== Stage 5: Deploying Docker Container ==='
                script {
                    if (isUnix()) {
                        sh """
                            docker stop ${CONTAINER_NAME} || true
                            docker rm ${CONTAINER_NAME} || true
                            docker run -d --name ${CONTAINER_NAME} -p ${PORT}:5000 ${APP_NAME}:latest
                        """
                    } else {
                        bat """
                            docker stop ${CONTAINER_NAME} 2>nul || ver>nul
                            docker rm ${CONTAINER_NAME} 2>nul || ver>nul
                            docker run -d --name ${CONTAINER_NAME} -p ${PORT}:5000 ${APP_NAME}:latest
                        """
                    }
                }
            }
        }

        stage('Verify & Health Check') {
            steps {
                echo '=== Stage 6: Verifying Container Health Check ==='
                sleep(time: 5, unit: 'SECONDS')
                script {
                    if (isUnix()) {
                        sh "curl -f http://localhost:${PORT}/health || exit 1"
                    } else {
                        bat "powershell -Command \"Invoke-RestMethod -Uri http://localhost:${PORT}/health\""
                    }
                }
            }
        }
    }

    post {
        success {
            echo "SUCCESS: Personal Diary Application built, tested, and deployed successfully!"
        }
        failure {
            echo "FAILURE: Build or Tests failed. Check Jenkins console logs for details."
        }
    }
}
