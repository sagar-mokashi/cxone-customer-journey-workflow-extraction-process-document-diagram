# Order Approval Process

This workflow manages the complete order lifecycle from quotation through customer and product approval, followed by order handling, review, and shipping. The process includes parallel approval steps and conditional routing based on approval status.

```mermaid
flowchart TD
    A((Start))
    B[Quotation Handling]
    C{Gateway}
    D[Approve Customer]
    E[Approve Product]
    F([Intermediate])
    G{Gateway}
    H[Order Handling]
    I{Gateway}
    J[Review Order]
    K((End))
    L[Shipping Handling]
    
    A --> B
    B --> C
    C --> D
    C --> E
    D --> F
    E --> F
    F -->|Approved| G
    G --> H
    G --> I
    I --> J
    I --> L
    J --> K

flowchart TD
    M((Start))
    N[Quotation Handling]
    O[Approve Order]
    P{Gateway}
    Q[Order Handling]
    R[Review Order]
    S[Shipping Handling]
    T((End))
    
    M --> N
    N --> O
    O -->|Approved| P
    P --> Q
    P --> R
    P --> S
    R --> T
```
