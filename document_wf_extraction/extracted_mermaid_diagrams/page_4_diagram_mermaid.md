# FTI Vendor Service Procurement

This workflow manages the end-to-end process of procuring services from an FTI vendor through an Interagency Data Base (IDB). It covers requirements definition, cost estimation, vendor quoting, funding allocation, service implementation, and financial tracking until final invoicing and acceptance.

```mermaid
flowchart TD
    A(("Start"))
    B["Requirements Definition"]
    C["Generate Cost Estimate"]
    D["Alternatives Analysis"]
    E["Convey Requirement To FTI Vendor (IDB)"]
    F["FTI Vendor Generates Quote(s)"]
    G["Internal FAA Customer Provides Funding"]
    H["Quote(s) Are Validated Then Ordered"]
    I["Track Status of Customer Funds"]
    J["Expense Customer Funds"]
    K["Services Are Invoiced"]
    L["Service & Site Acceptance"]
    M["Service Implementation"]
    
    A --> B
    B --> C
    C --> E
    E --> F
    F --> H
    H --> M
    M --> L
    L --> K
    K --> J
    J --> I
    G --> J
    D --> B
    C --> D
```
