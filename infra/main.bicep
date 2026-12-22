@description('Azure region for all AI resources')
param location string = resourceGroup().location

@description('Unique project prefix')
param prefix string = 'documind'

@description('Set true if your subscription has Azure OpenAI access approved')
param deployOpenAi bool = false

var suffix = uniqueString(resourceGroup().id)
var openAiName = toLower('${prefix}-aoai-${suffix}')
var searchName = toLower('${prefix}-srch-${suffix}')
var acrName = toLower('${prefix}acr${suffix}')
var acaEnvName = toLower('${prefix}-cae-${suffix}')
var acaAppName = toLower('${prefix}-api-${suffix}')

resource openAi 'Microsoft.CognitiveServices/accounts@2023-05-01' = if (deployOpenAi) {
  name: take(openAiName, 24)
  location: location
  kind: 'OpenAI'
  sku: {
    name: 'S0'
  }
  properties: {
    customSubDomainName: take(openAiName, 24)
    publicNetworkAccess: 'Enabled'
  }
}

resource aiSearch 'Microsoft.Search/searchServices@2023-11-01' = {
  name: take(searchName, 24)
  location: location
  sku: {
    name: 'basic'
  }
  properties: {
    replicaCount: 1
    partitionCount: 1
  }
}

resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: take(acrName, 24)
  location: location
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: true
  }
}

resource acaEnv 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: acaEnvName
  location: location
  properties: {}
}

resource containerApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: acaAppName
  location: location
  properties: {
    managedEnvironmentId: acaEnv.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8000
      }
    }
    template: {
      containers: [
        {
          name: 'documind-api'
          image: 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
        }
      ]
    }
  }
}

output openAiEndpoint string = deployOpenAi ? 'https://${take(openAiName, 24)}.openai.azure.com/' : 'skipped'
output searchServiceName string = aiSearch.name
output containerAppFqdn string = containerApp.properties.configuration.ingress.fqdn
