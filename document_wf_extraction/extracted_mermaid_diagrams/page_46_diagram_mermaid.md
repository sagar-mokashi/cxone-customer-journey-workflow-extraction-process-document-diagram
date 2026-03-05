# Purchase Requisition Process

This workflow manages the purchase requisition and approval process, routing requests through different payment methods (credit card or cash) and handling special cases for independent contractors. All purchases require controller approval with appropriate documentation based on the payment type selected.

```mermaid
flowchart TD
    A[Purchase Process]
    B[Complete Purchase Requisition Form]
    C{Approved}
    D[Purchase Requisition]
    E{Credit Card or Cash}
    F[Fill Out CCRP]
    G{It it an Independent Contractor?}
    H[Invoice CCPR]
    I[IC's Agreement filled out or on File]
    J[Obtain P.O. from Controller]
    K[Documents to Controller for Approval]
    L[Invoice P.O.]
    
    A --> B
    B --> C
    C -->|No| D
    C -->|Yes| E
    E -->|Credit Card| F
    E -->|Cash| G
    F --> H
    G -->|Yes| I
    G -->|No| J
    I --> J
    H --> K
    J --> L
    L --> K
```
