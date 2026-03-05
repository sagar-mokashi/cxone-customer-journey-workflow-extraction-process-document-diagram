# Voting Discussion Management Process

This workflow manages a formal discussion and voting process, including moderator-led discussions, conference calls, vote tallying, and dispute resolution. It handles the complete lifecycle from initial discussion receipt through vote counting, recounts if needed, and final disposition assignment.

```mermaid
flowchart TD
    A((Discussion Cycle))
    B[Receive Discussions]
    C((Warning))
    D[Mark as Discussed Processed]
    E[Announce Moderator Discussion]
    F{ }
    G[Delay 8 days from Discussion]
    H[Check Conference Call Compliance]
    I[Confirm Discussion]
    J[Conference Calls on Tues Wed Thurs 9 am]
    K{Any Issues?}
    L[Decrease Noise Level]
    M((Relay))
    N[Mark as Processed Phase 2]
    O[The Process will now Remain at this Point until the Moderator Confirms]
    P{ }
    Q[Escalation Remains in Progress]
    R[Announce Moderator Vote]
    S{Moderate Response Warning}
    T[Moderate Discussion Calls]
    U[Make Voting Announcement Phase 2]
    V((Announcements))
    W[Make Announcements]
    X((Voting Members))
    Y[Conference Call in Voting Week]
    Z[Check Conference Call Compliance]
    AA{Valid Voting Members?}
    AB[Underscore Current Disposition]
    AC{What was the Disposition?}
    AD[Assign Disposition 1-5 Days]
    AE[Waiting Task]
    AF[Delay 13 Days]
    AG((Delay 1 day))
    AH[Resolve Disposition Display]
    AI((Waiting Task))
    AJ[Set Status on Web Site]
    AK((Temporary Tray))
    AL[Announce Vote]
    AM[Prepare Results]
    AN{Got Enough Negative Votes?}
    AO[Distribute to Web Site]
    AP[Distribute E-mail Votes]
    AQ{Retrieve Vote Results}
    AR[Tally Votes 1st Pass]
    AS((Vote))
    AT{Reduce Vote Majority?}
    AU[Reduce Number of Affirmative Votes to Reduce Procedural Vote]
    AV[Reduce Votes with Variance to Reduce Procedural Vote]
    AW[Dispute Warning]
    AX[Dispute Warning]
    AY[Waiting List]
    AZ[Dispute Warning]
    BA[Update Votes]
    BB[Obtain To Two Solutions]
    BC[Modify Votes Change Week]
    BD[Modify Votes Recount]
    BE((End))
    BF[Notify Votes Recount Manager]
    BG[Notify Votes Recount Manager]
    BH[Make Vote Recount Announcement]
    BI{ }
    
    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    K -->|Yes| L
    K -->|No| N
    L --> M
    Y --> Z
    Z --> AA
    AA -->|No| AB
    AA -->|Yes| AC
    AC --> AD
    AD --> AE
    AE --> AG
    AG --> AJ
    AF --> AK
    AK --> AL
    AL --> AM
    AN -->|No| AO
    AO --> AP
    AP --> AQ
    AR --> AS
    AT -->|Yes| AU
    AT -->|No| AV
    AV --> BA
    BB --> BC
    BC --> BE
    BH --> BI
    BI --> BF
    AY --> AZ
    AZ --> AX
    R --> U
    U --> V
    Q --> W
```
