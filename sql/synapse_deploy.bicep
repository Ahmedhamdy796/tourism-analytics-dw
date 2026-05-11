@description('The location for all resources.')
param location string = resourceGroup().location

@description('Prefix for resource names.')
param resourcePrefix string = 'tourismdw'

@description('The admin login for the Synapse SQL Pool.')
param sqlAdministratorLogin string = 'sqladmin'

@description('The admin password for the Synapse SQL Pool.')
@secure()
param sqlAdministratorLoginPassword string

// 1. Storage Account (ADLS Gen2)
resource storageAccount 'Microsoft.Storage/storageAccounts@2022-09-01' = {
  name: '${resourcePrefix}store${uniqueString(resourceGroup().id)}'
  location: location
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    isHnsEnabled: true // Hierarchical Namespace for ADLS Gen2
  }
}

// 2. Blob Container for Raw Data
resource rawContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2022-09-01' = {
  name: '${storageAccount.name}/default/raw-data'
}

// 3. Synapse Workspace
resource synapseWorkspace 'Microsoft.Synapse/workspaces@2021-06-01' = {
  name: '${resourcePrefix}workspace${uniqueString(resourceGroup().id)}'
  location: location
  properties: {
    defaultDataLakeStorage: {
      accountUrl: storageAccount.properties.primaryEndpoints.dfs
      filesystem: 'default'
    }
    sqlAdministratorLogin: sqlAdministratorLogin
    sqlAdministratorLoginPassword: sqlAdministratorLoginPassword
  }
}

// 4. Dedicated SQL Pool (DW100c for Dev/Cost control)
resource sqlPool 'Microsoft.Synapse/workspaces/sqlPools@2021-06-01' = {
  parent: synapseWorkspace
  name: 'TourismDedicatedPool'
  location: location
  sku: {
    name: 'DW100c'
  }
  properties: {
    collation: 'SQL_Latin1_General_CP1_CI_AS'
    createMode: 'Default'
  }
}

// 5. Firewall Rule (Allow Azure Services)
resource firewallRule 'Microsoft.Synapse/workspaces/firewallRules@2021-06-01' = {
  parent: synapseWorkspace
  name: 'allowAll'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '255.255.255.255'
  }
}
