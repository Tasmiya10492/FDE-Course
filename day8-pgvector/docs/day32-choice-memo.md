# Day 32 - Managed Container Choice Memo

## Objective
Choose a suitable container platform for the HR Policy RAG Assistant.

## Option 1: Azure Container Apps
- Managed container hosting with less infrastructure management.
- Supports automatic scaling and revisions.
- Suitable for applications that need simple deployment and operation.
- Reduces the need to manage Kubernetes clusters.

## Option 2: Kubernetes
- Provides control over Pods, Deployments, Services and networking.
- Supports health probes, resource limits and rolling updates.
- Offers flexibility for complex microservice environments.
- Requires more operational knowledge and maintenance.

## Recommendation
Azure Container Apps is sufficient for the current HR Assistant pilot because the application can run as a container without requiring direct Kubernetes cluster management.

Kubernetes becomes worthwhile when the system needs complex orchestration, multiple interconnected services, advanced networking, custom scheduling or greater infrastructure control.

## Day 32 Practical Evidence
A local Kind Kubernetes cluster successfully deployed the HR Assistant.
Readiness and liveness probes were verified.
The image was updated from day32-v1 to day32-v2 and successfully rolled back to day32-v1.

## Azure Deployment Status
Azure Container Apps deployment remains pending because an authorised Azure subscription is not currently available. An approved training sandbox is required.

## Conclusion
Start with managed containers for the pilot. Adopt Kubernetes when application complexity and operational requirements justify the additional management effort.
