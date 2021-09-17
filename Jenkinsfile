pipeline {
  agent any

  stages {
    stage('test') {
      steps {
        sh 'pip3 install -r requirements-dev.txt'
        sh 'python3 -m pytest --doctest-modules .'
      }
    }
    stage('deploy quant-tradesys-api') {
      when {
        branch 'master'
      }
      steps {
        sh './ci-scripts/deploy.sh quant-tradesys-api'
        sh 'ssh root@quant-tradesys-api "supervisorctl restart quant-tradesys-api"'
        sh 'ssh root@quant-tradesys-api "supervisorctl restart quant-data-explorer"'
      }
    }
    stage('deploy quant-tradesys-testbed1') {
      when {
        branch 'master'
      }
      steps {
        sh './ci-scripts/deploy.sh quant-tradesys-testbed1'
      }
    }
    stage('deploy quant-tradesys-testbed-ui') {
      when {
        branch 'master'
      }
      steps {
        sh './ci-scripts/deploy.sh quant-tradesys-testbed-ui'
      }
    }
    stage('deploy quant-tradesys-pipeline') {
      when {
        branch 'master'
      }
      steps {
        sh './ci-scripts/deploy.sh quant-tradesys-pipeline'
      }
    }
  }
}
