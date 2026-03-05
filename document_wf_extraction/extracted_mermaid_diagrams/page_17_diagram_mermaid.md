# Customer Support Escalation Process

This workflow manages customer problem resolution through a multi-tiered support system, starting with a key account manager and escalating through first-level support, second-level support, and software developers as needed until the issue is resolved. The process includes decision points at each level to determine if escalation is necessary and provides feedback loops to communicate solutions back through the support chain.

```mermaid
flowchart TD
    A((Start))
    B[Customer has a problem]
    C[Get problem description]
    D{Can handle it myself?}
    E[Ask 1st level support]
    F[Answer received]
    G[Explain solution]
    H((End))
    I[Issue]
    J[Handle 1st level issue]
    K{Result?}
    L[Ask 2nd level support]
    M[Answer received]
    N[Provide feedback for account manager]
    O((End))
    P[Ticket received]
    Q[Handle 2nd level issue]
    R{Unsure?}
    S[Sometimes opinion of development is needed]
    T[Ask developer]
    U[Answer received]
    V[Fix in Next release]
    W[Insert into product backlog]
    X{Result?}
    Y[Provide feedback for 1st level support]
    Z((End))
    AA[Request from support]
    AB[Examine problem]
    AC[Provide feedback for 2nd level support]
    AD((End))
    
    B --> C
    C --> D
    D -->|no| E
    D -->|yes| F
    F --> G
    G --> H
    E --> I
    I --> J
    J --> K
    K -->|Issue resolved| F
    K -->|2nd level issue| L
    L --> P
    M --> N
    N --> O
    P --> Q
    Q --> R
    R -->|no| X
    R -->|yes| S
    S --> T
    T --> AA
    T --> U
    U --> V
    V --> W
    W --> X
    X -->|Issue resolved| Y
    Y --> Z
    Y --> M
    AA --> AB
    AB --> AC
    AC --> AD
```
