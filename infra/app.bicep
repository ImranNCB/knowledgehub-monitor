// Case Study 3 — first private cloud dashboard revision.
// This DOES NOT change the existing CS2 VNet/API/SQL or the Swiss foundation.
// No public ingress, no secrets, and ACR pull is scoped to the registry.
// The current frontend will display "No monitoring data available yet" until
// a private backend/API exists in Azure. This file is a T12 smoke deployment.

targetScope = 'resourceGroup'

@description('Must match the existing Container Apps Environment location.')
param location string = 'switzerlandnorth'

@description('Existing Container Apps Environment created by infra/main.bicep.')
param containerAppsEnvironmentName string = 'cae-kh-cs3-ch'

@description('Existing registry containing the image validated by T10.')
param registryName string = 'acrkhcs3wmtew3k4vycdw'

@description('New application name.')
param containerAppName string = 'ca-kh-dashboard-cs3-ch'

@description('Managed identity used ONLY to pull the private container image.')
param identityName string = 'id-kh-cs3-acrpull'

@description('T10 immutable ACR digest, pinned for the T12 deployment.')
param imageReference string = 'acrkhcs3wmtew3k4vycdw.azurecr.io/knowledgehub-dashboard@sha256:df40439d046d09f129ca7f6e9dedad4e524c4863abaac2e5e089d44a68c24090'

var tags = {
  project: 'KnowledgeHub'
  phase: 'CS3'
  managedBy: 'Bicep'
}

resource environment 'Microsoft.App/managedEnvironments@2025-07-01' existing = {
  name: containerAppsEnvironmentName
}

resource registry 'Microsoft.ContainerRegistry/registries@2025-04-01' existing = {
  name: registryName
}

resource pullIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: identityName
  location: location
  tags: tags
}

// Standard AcrPull role; no push/admin credentials granted to the container.
resource acrPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, pullIdentity.id, 'AcrPull')
  scope: registry
  properties: {
    principalId: pullIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
  }
}

resource dashboard 'Microsoft.App/containerApps@2025-07-01' = {
  name: containerAppName
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${pullIdentity.id}': {}
    }
  }
  properties: {
    environmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        targetPort: 5001
        transport: 'auto'
        allowInsecure: false
      }
      registries: [
        {
          server: '${registryName}.azurecr.io'
          identity: pullIdentity.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'dashboard'
          image: imageReference
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 1
      }
    }
  }
  tags: tags
  dependsOn: [
    acrPull
  ]
}

output appName string = dashboard.name
output appId string = dashboard.id
output image string = imageReference
