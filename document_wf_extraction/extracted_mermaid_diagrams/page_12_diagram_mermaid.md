# Pizza Order and Delivery

This workflow manages the complete pizza ordering process from customer selection through preparation, delivery, and payment. It coordinates activities across customer, clerk, chef, and delivery roles, including handling customer inquiries about delayed orders.

```mermaid
flowchart TD
    A((Hungry for pizza))
    B[Select a pizza]
    C[Order a pizza]
    D{Event Gateway}
    E([pizza received])
    F[Ask for the pizza]
    G([60 minutes])
    H[Pay the pizza]
    I[Eat the pizza]
    J((Hunger satisfied))
    K([pizza order])
    L((Order received))
    M{where is my pizza?}
    N[Calm customer]
    O([receipt])
    P[Bake the pizza]
    Q([pizza])
    R([money])
    S[Deliver the pizza]
    T[Receive payment]
    U((End))
    
    A --> B
    B --> C
    C --> D
    D --> E
    D --> G
    G --> F
    E --> H
    H --> I
    I --> J
    C --> K
    K --> L
    L --> M
    F --> M
    M --> N
    N --> F
    L --> P
    P --> Q
    Q --> S
    S --> E
    S --> T
    H --> R
    R --> T
    T --> O
    O --> J
    T --> U
```
