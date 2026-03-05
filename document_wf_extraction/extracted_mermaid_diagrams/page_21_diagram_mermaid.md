# IT Support Ticket Management

This workflow manages the resolution of IT support issues through a two-tier support system. Issues are initially handled by first-level support, and if unresolved, escalated to second-level support for further investigation, potential product backlog insertion, or scheduling for the next release before notifying the account manager and closing the ticket.

```mermaid
flowchart TD
    A((Issue received))
    B[Open ticket]
    C[edit 1st level ticket]
    D{Result?}
    E[Send mail to account manager]
    F[Close ticket]
    G(( ))
    H[edit 2nd level ticket]
    I{Result?}
    J[Fix in Next release]
    K[Insert issue into product backlog]
    
    A --> B
    B --> C
    C --> D
    D -->|Issue resolved| E
    E --> F
    F --> G
    D -->|2nd level issue| H
    H --> I
    I -->|Issue resolved| K
    I --> J
    J --> K
    K --> E
```
