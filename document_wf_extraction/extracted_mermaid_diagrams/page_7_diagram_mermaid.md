# Employee Recruitment Process

This workflow manages the end-to-end hiring process from identifying staffing needs through posting positions, screening and interviewing candidates, making offers, and onboarding new employees. It involves coordination between HR and operational divisions with feedback loops for rejected offers and unqualified candidate pools.

```mermaid
flowchart TD
    A[/"Input"/]
    B["Operational Division (Op Div) identifies staffing need and notifies HR"]
    C[/"Process"/]
    D["HR provides Op Div with Data Sheet to fill out"]
    E["HR receives data sheet and gets executive approval"]
    F["HR posts solicitation for applicants"]
    G["HR compiles applicants and sends to Op Div"]
    H["Op Div screens applicants and gives names to HR"]
    I["HR schedules initial interviews"]
    J["Op Div completes initial interviews and notifies HR of names for second interviews"]
    K["HR schedules second interviews with candidates and Op Div"]
    L["Following interviews Op Div notifies HR of its selection"]
    M["HR notifies candidate and sends candidate an offer letter"]
    N["HR receives candidate's signed offer letter"]
    O["HR creates new personnel folder for candidate and schedules start date"]
    P[/"Output"/]
    Q["Candidate officially hired and New Employee Onboarding Process begins"]
    R["If candidate does not accept offer, the next qualified applicant is made an offer"]
    S["If no candidates are qualified, data sheet is revised with more detailed requirements/qualifications and process starts from beginning"]
    
    A --> B
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> N
    N --> O
    O --> P
    P --> Q
    M --> R
    R --> M
    S --> D
```
