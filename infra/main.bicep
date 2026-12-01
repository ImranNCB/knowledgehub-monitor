// CS3 Knowledge Hub foundation for a Switzerland North Azure deployment.
// This creates a separate Swiss regional network, because the existing
// vnet-kh-workload lives in West Europe and cannot host a Swiss ACA environment.
// Deployment is NOT automatic; inspect az deployment group what-if first.
targetScope = 'resourceGroup'

@description('Swiss deployment region. Verify policy allows Switzerland North.')
param location string = 'switzerlandnorth'

@description('New CS3 VNet, separate from CS2 West Europe VNets.')
param cs3VnetName string = 'vnet-kh-cs3-ch'

@description('New regional VNet address space. Verify non-overlap before future peering.')
param cs3VnetCidr string = '10.22.0.0/16'

@description('Dedicated ACA subnet in Switzerland North.')
param acaSubnetName string = 'snet-aca-cs3'

@description('At least /27 for workload profiles; /26 selected.')
param acaSubnetCidr string = '10.22.0.0/26'

@description('Globally unique lowercase registry name.')
param registryName string = 'acrkhcs3${uniqueString(resourceGroup().id, location)}'

param logWorkspaceName string = 'law-kh-cs3-ch'
param acaEnvironmentName string = 'cae-kh-cs3-ch'

var tags = {
  project: 'KnowledgeHub'
  phase: 'CS3'
  managedBy: 'Bicep'
}

resource cs3Vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: cs3VnetName
  location: location
  properties: {
    addressSpace: {
      addressPrefixes: [
        cs3VnetCidr
      ]
    }
  }
  tags: tags
}

resource acaSubnet 'Microsoft.Network/virtualNetworks/subnets@2024-05-01' = {
  parent: cs3Vnet
  name: acaSubnetName
  properties: {
    addressPrefix: acaSubnetCidr
    delegations: [
      {
        name: 'container-apps-delegation'
        properties: {
          serviceName: 'Microsoft.App/environments'
        }
      }
    ]
  }
}

resource registry 'Microsoft.ContainerRegistry/registries@2025-04-01' = {
  name: registryName
  location: location
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
  }
  tags: tags
}

resource logWorkspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logWorkspaceName
  location: location
  properties: {
    retentionInDays: 30
    sku: {
      name: 'PerGB2018'
    }
  }
  tags: tags
}

// Only the ACA managed environment is created here, not a Container App.
resource acaEnvironment 'Microsoft.App/managedEnvironments@2025-07-01' = {
  name: acaEnvironmentName
  location: location
  properties: {
    vnetConfiguration: {
      infrastructureSubnetId: acaSubnet.id
      internal: false
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logWorkspace.properties.customerId
        sharedKey: logWorkspace.listKeys().primarySharedKey
      }
    }
    zoneRedundant: false
  }
  tags: tags
}

output location string = location
output cs3VnetId string = cs3Vnet.id
output subnetId string = acaSubnet.id
output registryName string = registry.name
output registryLoginServer string = registry.properties.loginServer
output containerAppsEnvironmentName string = acaEnvironment.name
output containerAppsEnvironmentId string = acaEnvironment.id
