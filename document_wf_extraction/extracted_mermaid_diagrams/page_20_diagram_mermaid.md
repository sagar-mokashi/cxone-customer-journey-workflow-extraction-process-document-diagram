# VIP Customer Support

This workflow manages problem resolution for VIP customers through a key account manager who either handles issues directly or escalates them to a trouble ticket system. The process ensures VIP customers receive personalized support with solutions communicated back through their dedicated account manager.

```mermaid
flowchart TD
    A(("Start"))
    B(("Customer has a problem"))
    C["Get problem description"]
    D{"Can handle myself?"}
    E["Send mail to support system"]
    F(["Answer received"])
    G["Explain solution"]
    H(("End"))
    I(("Message receive"))
    J(("Message receive"))
    K(("Message receive"))
    L(("Message receive"))
    M(("Message receive"))
    
    A --> B
    I --> C
    J --> C
    B --> C
    C --> D
    D -->|no| E
    E --> K
    D -->|yes| F
    L --> F
    F --> G
    G --> M
    G --> H
```
