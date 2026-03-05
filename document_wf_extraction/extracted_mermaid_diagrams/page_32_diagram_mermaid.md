# Order Approval Process

This workflow manages the complete order lifecycle from quotation through approval, order handling, and shipping, culminating in a final order review. It includes parallel approval of both customer and product before proceeding to fulfillment activities.

```mermaid
flowchart TD
    A((Start))
    B[Quotation Handling]
    C[Approve Order]
    D([Intermediate Event])
    E{Gateway}
    F[Order Handling]
    G[Shipping Handling]
    H{Gateway}
    I[Review Order]
    J((End))
    
    A --> B
    B --> C
    C -->|Approved| E
    D --> C
    E --> F
    E --> G
    F --> H
    G --> H
    H --> I
    I --> J

flowchart TD
    K((Start))
    L[Approve Customer]
    M[Approve Product]
    N((End))
    
    K --> L
    K --> M
    L --> N
    M --> N
```
