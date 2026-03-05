# Customer Support Ticket Management

This workflow manages customer problem resolution through a multi-tiered support system. When VIP customers report issues, key account managers either resolve them directly or escalate to 1st/2nd level support agents, with complex issues potentially involving software developers before resolution is communicated back to the customer.

```mermaid
flowchart TD
    A((Start))
    B{ }
    C((End))
    D((Customer has a problem))
    E[Get problem description]
    F{Can handle myself?}
    G[Send mail to support system]
    H[Answer received]
    I[Explain solution]
    J((End))
    K((Issue received))
    L[Open ticket]
    M[edit 1st level ticket]
    N{Result?}
    O[Send mail to account manager]
    P[Close ticket]
    Q((End))
    R[edit 2nd level ticket]
    S{Result?}
    T[Insert issue into product backlog]
    U((Ticket received))
    V[Classify ticket]
    W[Handle 1st level issue]
    X[Document 1st level result]
    Y((End))
    Z((Ticket received))
    AA[Handle 2nd level issue]
    AB{Unsure?}
    AC[Document 2nd level result]
    AD((End))
    AE[Sometimes opinion of development is needed]
    AF[Ask developer]
    AG((Request from support))
    AH[Examine problem]
    AI[Provide feedback for 2nd level support]
    AJ((End))
    
    A --> B
    B --> D
    D --> E
    E --> F
    F -->|no| G
    F -->|yes| I
    G --> H
    H --> I
    I --> J
    B --> C
    K --> L
    L --> M
    M --> N
    N -->|Issue resolved| O
    N -->|2nd level issue| R
    O --> P
    P --> Q
    R --> S
    S -->|Issue resolved| O
    S -->|Fix in Next release| T
    U --> V
    V --> W
    W --> X
    X --> Y
    Z --> AA
    AA --> AB
    AB -->|no| AC
    AB -->|yes| AE
    AC --> AD
    AE --> AF
    AF --> AA
    AG --> AH
    AH --> AI
    AI --> AJ
    G -.-> K
    O -.-> H
    L -.-> U
    X -.-> M
    R -.-> Z
    AC -.-> R
    AF -.-> AG
    AI -.-> AA
```
