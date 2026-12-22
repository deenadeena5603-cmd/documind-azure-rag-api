# Enterprise Azure Cloud & Security Policy

1. Storage Security: All Azure Storage accounts must enforce TLS 1.2 or higher and disable public blob access by default.
2. Identity & Secrets: Production applications must use Managed Identity for Azure-to-Azure authentication and store all API keys in Azure Key Vault.
3. Networking: Azure SQL Databases and Azure AI Search services must use Private Endpoints in production environments.
4. Cost Governance: Development resource groups must be tagged with owner and environment, and deleted when testing is complete.
