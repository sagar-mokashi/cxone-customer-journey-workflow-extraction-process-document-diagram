# Goods Shipment Processing

This workflow manages the complete process of preparing and shipping goods, including determining the delivery method (normal post or special carrier), handling insurance requirements, packaging, and preparing items for pickup. The process branches based on shipment type and insurance needs before converging at the final pickup stage.

```mermaid
flowchart TD
    A((Goods to ship))
    B[Decide if normal post or special shipment]
    C{Mode of delivery}
    D[Check if extra insurance is necessary]
    E{Gateway}
    F[Take out extra insurance]
    G[Fill in a Post label]
    H[Request quotes from carriers]
    I[Assign a carrier & prepare paperwork]
    J[Package goods]
    K[Add paperwork and move package to pick area]
    L((Goods available for pick))
    
    A --> B
    B --> C
    C -->|Normal Post| D
    C -->|Special Carrier| H
    D --> E
    E -->|extra insurance required| F
    E -->|Always| G
    F --> G
    H --> I
    B --> J
    G --> K
    I --> K
    J --> K
    K --> L
```
