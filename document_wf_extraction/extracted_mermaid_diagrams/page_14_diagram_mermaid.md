# New Patient Central Intake

This workflow manages the complete patient intake process from initial PCP referral through eligibility verification, screening, assessment, treatment planning, and appointment scheduling. It includes decision points for determining appropriate services and pathways leading to either ongoing appointment series or discharge back to the referring provider.

```mermaid
flowchart TD
    A[PCP REFERRAL]
    B[REFERRAL]
    C[PATIENT]
    D[ELG]
    E[INTAKE]
    F[REFERRAL]
    G{PROCESS}
    H[APPT]
    I[GREETING]
    J[PROCESS MANAGER]
    K[APPT]
    L[SCREENING]
    M[REVIEW ASSESS]
    N[INTAKE ASSESSMENT]
    O[EVAL MEDICATION]
    P[REV WALK]
    Q[ASSESS]
    R[INITIAL SERVICES/EDUCATION]
    S[TREATMENT PLANNING/EDUCATION]
    T[SCHEDULE]
    U[APPT]
    V[PROCESS]
    W{DECISION}
    X[APPT SERIES]
    Y[DISCHARGE]
    Z[PCP REFERRAL]
    
    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    J --> K
    K --> L
    M --> N
    N --> O
    P --> Q
    R --> S
    T --> U
    V --> W
    W --> X
    X --> Y
```
