# TSO Outage Request Management

This workflow manages the submission, review, and approval process for outage requests submitted to a Transmission System Operator (TSO). It includes validation of request completeness, feasibility assessment, and notification of approval or rejection with final REMIT system updates.

```mermaid
flowchart TD
    A["1. Submit outage request form to TSO"]
    B["2. Review outage request form for completeness"]
    C{"3. Form complete?"}
    D["4. Contact unit requesting missing information"]
    E["5. Update outage request form"]
    F["6. Assess feasibility of outage request"]
    G{"7. Outage Feasible?"}
    H["8. Email unit to reject outage & provide reasons"]
    I["9. Inform unit that outage can proceed"]
    J["10. Update REMIT"]
    
    A --> B
    B --> C
    C -->|No| D
    D --> E
    E --> B
    C -->|Yes| F
    F --> G
    G -->|Yes| I
    G -->|No| H
    I --> J
```
