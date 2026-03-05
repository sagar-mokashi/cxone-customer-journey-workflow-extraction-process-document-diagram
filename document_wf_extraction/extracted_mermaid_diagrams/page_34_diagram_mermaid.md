# Nobel Prize Selection Process

This workflow manages the annual Nobel Prize in Medicine selection process, from sending nomination invitations and collecting candidate assessments to final laureate selection and award ceremony. It coordinates activities across multiple stakeholders including the Nobel Committee, nominators, expert reviewers, and the Nobel Assembly over a multi-month evaluation period.

```mermaid
flowchart TD
    A(("September Year n-1"))
    B["Send Nomination Form"]
    C["Collect Completed Forms"]
    D["Screen & Select Preliminary Candidates"]
    E["Determine Need for Expert Assistance"]
    F{"Expert Assistance Required?"}
    G["Send List of Preliminary Candidates"]
    H["Collect Candidates Assessment Reports"]
    I["Select Final Candidates and their works"]
    J["Write Recommendations"]
    K["Send Report with Recommendations"]
    L["Hold Nobel Prize Award Ceremony"]
    M((End))
    N((Start))
    O["Identify Potential Nominee(s)"]
    P["Send Nominee Completed Form(s)"]
    Q((End))
    R((Start))
    S["Assess Candidate Work"]
    T["Send Candidates Assessment Report"]
    U((End))
    V((Start))
    W["Discuss Candidates (Meeting 1)"]
    X["Select Laureate (Meeting 2)"]
    Y["Announce Nobel Prize Laureates"]
    Z(("Announcement Made"))
    AA((Start))
    AB["Announcement"]
    AC((End))
    
    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F -->|Yes| G
    F -->|No| H
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    B -->|Nomination Invitation| O
    O --> P
    P -->|Completed Nomination Forms| C
    G -->|List of Candidates to be Assessed| S
    S --> T
    T -->|Assessment| H
    I -->|Candidates Assessments| W
    W --> X
    X --> Y
    K -->|Report with Recommendations| Y
    Y --> Z
    Y --> AB
```
