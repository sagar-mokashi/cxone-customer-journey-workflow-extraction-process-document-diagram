# Order Approval Process

This workflow manages the complete order lifecycle from quotation through approval, handling, shipping, and final review. It includes a conditional approval gateway that routes orders to either standard order handling or direct shipping before converging for final review.

```mermaid
flowchart TD
    A((Start))
    B[Quotation Handling]
    C[Approve Order]
    D{ }
    E[Order Handling]
    F[Shipping Handling]
    G{ }
    H[Review Order]
    I((End))
    
    A --> B
    B --> C
    C --> D
    D -->|Approved| E
    D --> F
    E --> G
    F --> G
    G --> H
    H --> I
```
