# Order Fulfillment Process

This workflow manages the complete order processing cycle from receipt through delivery, including availability checks, procurement when needed, shipping, payment settlement, and customer communication for delays or unavailable items.

```mermaid
flowchart TD
    A((Order received))
    B[Check availability]
    C{Article available}
    D[Ship article]
    E[Financial settlement]
    F((Payment received))
    G[Procurement]
    H((Late delivery))
    I[Inform customer]
    J((Customer informed))
    K[Inform customer]
    L[Remove article from calatogue]
    M((Article removed))
    
    A --> B
    B --> C
    C -->|yes| D
    D --> E
    E --> F
    C -->|no| G
    G --> D
    H --> I
    I --> J
    G -->|undeliverable| K
    K --> L
    L --> M
```
