# VIP Customer Support Escalation

This workflow manages problem resolution for VIP customers through a multi-tiered support system. Issues are escalated from Key Account Manager through 1st level support, 2nd level support, and potentially to software developers until resolved, with feedback provided at each level.

```mermaid
flowchart TD
    A((Start))
    B[VIP customer]
    C[Customer Has a Problem]
    D[Key Account Manager]
    E[Get problem description]
    F{Can handle myself?}
    G[Ask 1st level support]
    H[1st level support agent]
    I[2nd level issue]
    J{Result?}
    K{Unsure?}
    L[Ask 2nd level support]
    M[2nd level support agent]
    N[Ask developer]
    O[Software developer]
    P[VIP customer]
    Q[Explain solution]
    R[Key account manager]
    S[Provide feedback for account manager]
    T[Provide feedback for 1st level support]
    U[Provide feedback for 2nd level support]
    V((End))
    
    A --> B
    B --> C
    C --> D
    C --> E
    E --> F
    F -->|yes| Q
    F -->|no| D
    D --> G
    G --> H
    H --> I
    H --> J
    H --> K
    J -->|issue resolved| R
    K --> H
    H --> T
    I --> L
    L --> M
    M --> M
    M --> N
    N --> O
    M --> U
    T --> M
    Q --> V
    R --> S
```
