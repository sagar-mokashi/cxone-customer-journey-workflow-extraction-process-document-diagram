# Order Approval Process

This workflow manages the complete order lifecycle from initial quotation through approval, parallel processing of order and shipping tasks, and final review before completion. It includes decision gating after approval and synchronized handling of order fulfillment and shipping activities.

```mermaid
flowchart TD
    A((Start))
    B[Quotation Handling]
    C[Approve Order]
    D{Gateway after Approve Order}
    E[Order Handling]
    F[Shipping Handling]
    G{Parallel Gateway - Join}
    H[Review Order]
    I((End))
    
    A --> B
    B --> C
    C -->|Approved| D
    D --> E
    D --> F
    E --> G
    F --> G
    G --> H
    H --> I
```
