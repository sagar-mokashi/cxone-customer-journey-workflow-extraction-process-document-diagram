# Property Management and Accountability

This workflow manages the lifecycle of accountable property from activation through transfer/disposal, including annual physical inventory reconciliation. It coordinates activities across logistics, property locations, and financial management to maintain accurate property records in DPROP and ensure proper accounting.

```mermaid
flowchart TD
    A[Property Mgmt]
    B[13. Project Manager notifies Property Specialist asset is configured and placed into service]
    C[14. Logistics Property Specialist verifies DPROP data and enters activation date]
    D[15a. Property Custodian or Project Manager determines if transfer or disposal appropriate and completes Form 1348-1A]
    E[15b. Form 1348-1A is reviewed and approved by an authorized supervisory]
    F[16. Accountable Property Officer approves transfer or disposal and forwards to Logistics.]
    G[17. Based on approved 1348-1A, Logistics contacts DRMO and updates DPROP]
    H[18a. Logistics conducts annual physical inventory at all locations.]
    I[19. Logistics and property custodians reconcile physical inventory discrepancies and update DPROP.]
    J[18b. Hand receipt holders annually recertify possession and location of accountable property.]
    K[20. FM Accountant reconciles depreciation and subsidiary ledger to general ledger monthly.]
    
    A --> B
    B --> C
    B --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    H --> J
    C --> K
```
