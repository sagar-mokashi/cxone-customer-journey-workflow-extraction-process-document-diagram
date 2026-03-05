# Purchase Order Process

This workflow manages the complete procurement cycle from submitting a purchase request through vendor selection, quote collection, approval processes, to final payment submission. It includes feedback loops for denied requests and ensures adequate vendor quotes are obtained before proceeding with purchases.

```mermaid
flowchart TD
    A(["Submit request to the purchasing department"])
    B["Investigate vendors"]
    C["Request quotes from vendors for the item needed"]
    D{"Do you have enough quotes?"}
    E["Select a vendor"]
    F["Submit purchase requisition for approval"]
    G{"Was the purchase order approved?"}
    H["Issue purchase order to vendor"]
    I["Review reason for denial"]
    J["Receive invoice from vendor"]
    K["Receive goods/completed service"]
    L["Review order"]
    M(["Submit payment"])
    
    A --> B
    B --> C
    C --> D
    D -->|YES| E
    D -->|NO| C
    E --> F
    F --> G
    G -->|YES| H
    G -->|NO| I
    I --> A
    H --> J
    J --> K
    K --> L
    L --> M
```
